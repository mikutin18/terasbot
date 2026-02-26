import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
from aiohttp import web
import time
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from curl_cffi.requests import AsyncSession
from dotenv import load_dotenv

load_dotenv()

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")
PORT = int(os.getenv("PORT", 8080))

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.presences = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        self.session = None
        self.db_client = None
        self.twitch_token = None
        self.twitch_token_expires = 0
        self.viimeisin_live_status = {} # Tallennetaan tilapäisesti kuka on livenä

    async def setup_hook(self):
        if self.session is None:
            self.session = aiohttp.ClientSession()
        if self.db_client is None:
            self.db_client = AsyncIOMotorClient(MONGO_URL)
        
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        await self.tree.sync()
        if not self.main_loop.is_running():
            self.main_loop.start()
            
        print(f"✅ TeräsBot käynnissä. Portti: {PORT}")

        app = web.Application()
        app.add_routes([web.get('/', lambda r: web.json_response({"status": "ok"}))])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', PORT).start()

    async def hae_twitch_token(self):
        if self.twitch_token and time.time() < self.twitch_token_expires:
            return self.twitch_token
        url = "https://id.twitch.tv/oauth2/token"
        params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
        async with self.session.post(url, params=params) as resp:
            if resp.status == 200:
                data = await resp.json()
                self.twitch_token = data.get("access_token")
                self.twitch_token_expires = time.time() + data.get("expires_in", 3600) - 60
                return self.twitch_token
        return None

    @tasks.loop(seconds=15)
    async def main_loop(self):
        await asyncio.sleep(1)
        t_token = await self.hae_twitch_token()
        kaikki_t_docs = await self.twitch_col.find({}).to_list(length=None)
        kaikki_k_docs = await self.kick_col.find({}).to_list(length=None)
        
        uniikit_t = list(set([d["nimi"] for d in kaikki_t_docs]))
        uniikit_k = list(set([d["nimi"] for d in kaikki_k_docs]))
        nyt_livessa = {}

        # Twitch-tarkistus
        if t_token and uniikit_t:
            for i in range(0, len(uniikit_t), 100):
                chunk = uniikit_t[i:i+100]
                url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in chunk])
                headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
                async with self.session.get(url, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for s in data.get("data", []):
                            nyt_livessa[f"twitch-{s['user_login'].lower()}"] = True

        # Kick-tarkistus
        for knimi in uniikit_k:
            res = await tarkista_kick_api(knimi)
            if res.get("live"): nyt_livessa[f"kick-{knimi.lower()}"] = True

        self.viimeisin_live_status = nyt_livessa # Päivitetään listakomentoja varten

        # (Ilmoitusten lähetyslogiikka pysyy samana kuin aiemmin...)
        # ... [tässä välissä on aiempi ilmoituskoodi] ...

bot = TerasBot()

async def tarkista_kick_api(nimi):
    async with AsyncSession(impersonate="chrome110") as s:
        try:
            r = await s.get(f"https://kick.com/api/v1/channels/{nimi}")
            if r.status_code == 200:
                d = r.json()
                return {"live": d.get("livestream") is not None}
        except: pass
    return {"live": False}

# --- PÄIVITETYT LISTAKOMENNOT ---

@bot.tree.command(name="twitch_lista", description="Näytä seurattavat Twitch-kanavat ja kuka on livenä")
async def twitch_lista(interaction: discord.Interaction):
    docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not docs:
        return await interaction.response.send_message("Ei seurattavia Twitch-kanavia.")
    
    lista = []
    for d in docs:
        nimi = d['nimi']
        status = " 🔴 **LIVE**" if f"twitch-{nimi}" in bot.viimeisin_live_status else ""
        lista.append(f"• {nimi}{status}")
    
    emb = discord.Embed(title="💜 Seurattavat Twitch-kanavat", description="\n".join(lista), color=0x9146FF)
    await interaction.response.send_message(embed=emb)

@bot.tree.command(name="kick_lista", description="Näytä seurattavat Kick-kanavat ja kuka on livenä")
async def kick_lista(interaction: discord.Interaction):
    docs = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not docs:
        return await interaction.response.send_message("Ei seurattavia Kick-kanavia.")
    
    lista = []
    for d in docs:
        nimi = d['nimi']
        status = " 🔴 **LIVE**" if f"kick-{nimi}" in bot.viimeisin_live_status else ""
        lista.append(f"• {nimi}{status}")
    
    emb = discord.Embed(title="💚 Seurattavat Kick-kanavat", description="\n".join(lista), color=0x53fc18)
    await interaction.response.send_message(embed=emb)

# --- MUUT KOMENNOT (Ennallaan) ---
@bot.tree.command(name="twitch_lisaa", description="Lisää Twitch-kanava")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Seurataan: {n}")

bot.run(DISCORD_TOKEN)
