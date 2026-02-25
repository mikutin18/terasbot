import os
import urllib.parse
from dotenv import load_dotenv

load_dotenv()

import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
from aiohttp import web
import time
from motor.motor_asyncio import AsyncIOMotorClient
from curl_cffi.requests import AsyncSession

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")
PORT = int(os.getenv("PORT", 8080))

# Massiivinen kapasiteetti: 75 kanavaa per palvelin
MAX_CHANNELS = 75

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
        self.active_streams = {} # Paikallinen seuranta

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        self.db_client = AsyncIOMotorClient(MONGO_URL)
        db = self.db_client["terasbot_db"]
        
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"] # TUPLASUOJA: Tietokanta lähetetyille viesteille
        
        await self.tree.sync()
        if not self.main_loop.is_running():
            self.main_loop.start()
        print(f"✅ TeräsBot on valmis ja slash-komennot synkronoitu.")

        # --- WEB API (Dashboard-yhteys) ---
        app = web.Application()
        app.add_routes([
            web.get('/', self.api_etusivu),
            web.get('/api/dashboard', self.api_dashboard),
            web.post('/api/save_settings', self.api_save_settings)
        ])
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', PORT)
        await site.start()

    async def api_etusivu(self, request): 
        return web.json_response({"status": "online"})

    async def api_dashboard(self, request):
        auth_header = request.headers.get("Authorization")
        if not auth_header: return web.json_response({"error": "No token"}, status=401)
        token = auth_header.replace("Bearer ", "")
        headers = {"Authorization": f"Bearer {token}"}
        async with self.session.get("https://discord.com/api/users/@me", headers=headers) as r:
            user_info = await r.json()
        async with self.session.get("https://discord.com/api/users/@me/guilds", headers=headers) as r:
            guilds_info = await r.json()
        admin_guilds = [{"id": g["id"], "name": g["name"], "icon": g.get("icon")} 
                        for g in guilds_info if (int(g.get("permissions", 0)) & 0x20) == 0x20]
        return web.json_response({"user": user_info, "guilds": admin_guilds})

    async def api_save_settings(self, request):
        data = await request.json()
        await self.config_col.update_one({"guild_id": int(data["guild_id"])},
            {"$set": {"channel_id": int(data["channel_id"]), "ping_role_id": int(data["ping_role_id"])}}, upsert=True)
        return web.json_response({"status": "ok"})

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

    @tasks.loop(seconds=60)
    async def main_loop(self):
        t_token = await self.hae_twitch_token()
        kaikki_t_docs = await self.twitch_col.find({}).to_list(length=None)
        kaikki_k_docs = await self.kick_col.find({}).to_list(length=None)
        uniikit_t_nimet = list(set([d["nimi"] for d in kaikki_t_docs]))
        uniikit_k_nimet = list(set([d["nimi"] for d in kaikki_k_docs]))
        globaalisti_livessa = {}

        if t_token and uniikit_t_nimet:
            url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in uniikit_t_nimet])
            headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
            async with self.session.get(url, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for s in data.get("data", []):
                        img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
                        globaalisti_livessa[f"twitch-{s['user_login'].lower()}"] = {
                            "title": s['title'], "user": s['user_name'], "game": s['game_name'], 
                            "url": f"https://twitch.tv/{s['user_login']}", "img": img, "color": 0x9146FF
                        }

        for knimi in uniikit_k_nimet:
            res = await tarkista_kick_api(knimi)
            if res["live"]: globaalisti_livessa[f"kick-{knimi.lower()}"] = res

        for guild in self.guilds:
            conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
            chan = guild.get_channel(conf.get("channel_id"))
            if not chan: continue

            palvelimen_seurattavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                     [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
            
            for key in palvelimen_seurattavat:
                stream_id = f"{guild.id}-{key}"
                
                if key in globaalisti_livessa:
                    # TUPLASUOJA: Tarkistetaan tietokannasta onko tästä striimistä jo ilmoitettu
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    
                    if not ilmoitettu:
                        info = globaalisti_livessa[key]
                        emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                        emb.set_author(name=f"{info['user']} on nyt livenä!")
                        if info.get("game"): emb.add_field(name="Peli", value=info["game"], inline=True)
                        emb.set_footer(text=f"TeräsBot | Yhteiskapasiteetti: {MAX_CHANNELS} kanavaa")
                        if info.get("img"): emb.set_image(url=info["img"])
                        content = f"<@&{conf['ping_role_id']}>" if conf.get("ping_role_id") else ""
                        
                        try:
                            msg = await chan.send(content=content, embed=emb)
                            # Tallennetaan viesti tietokantaan, jotta toinen botti ei lähetä tuplaa
                            await self.sent_alerts_col.update_one(
                                {"stream_key": stream_id},
                                {"$set": {"msg_id": msg.id, "guild_id": guild.id, "channel_id": chan.id}},
                                upsert=True
                            )
                        except: pass
                else:
                    # Striimi loppui: poistetaan ilmoitus ja tietokantamerkintä
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    if ilmoitettu:
                        try:
                            msg_chan = self.get_channel(ilmoitettu["channel_id"])
                            if msg_chan:
                                vanha_viesti = await msg_chan.fetch_message(ilmoitettu["msg_id"])
                                await vanha_viesti.delete()
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})

bot = TerasBot()

# --- SLASH-KOMENNOT ---

@bot.tree.command(name="ohje", description="Näytä kaikki komennot")
async def ohje(interaction: discord.Interaction):
    embed = discord.Embed(title="TeräsBot - Ohjeet", color=0x3498db)
    embed.add_field(name="⚙️ ASETUKSET (Admin)", value="`/aseta_kanava` - Ilmoituskanava\n`/aseta_rooli` - Pingattava rooli\n`/rooli_seuranta` - Massalisäys roolista", inline=False)
    embed.add_field(name="💜 Suoratoisto (Raja 75)", value="`/twitch_lisaa [nimi]`\n`/kick_lisaa [nimi]`\n`/poista [nimi]`", inline=False)
    embed.set_footer(text=f"Yhteiskapasiteetti: {MAX_CHANNELS} kanavaa per palvelin")
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="aseta_kanava", description="Aseta ilmoituskanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await interaction.response.defer(ephemeral=True)
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.followup.send(f"✅ Kanava asetettu: {kanava.mention}")

@bot.tree.command(name="aseta_rooli", description="Aseta ping-rooli")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await interaction.response.defer(ephemeral=True)
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"ping_role_id": rooli.id}}, upsert=True)
    await interaction.followup.send(f"✅ Ping-rooli asetettu: {rooli.name}")

@bot.tree.command(name="rooli_seuranta", description="Lisää striimaajat roolista")
@app_commands.checks.has_permissions(administrator=True)
async def rooli_seuranta(interaction: discord.Interaction, rooli: discord.Role):
    await interaction.response.defer()
    lisatyt = 0
    for member in rooli.members:
        twitch_nimi = None
        for activity in member.activities:
            if isinstance(activity, discord.Streaming) and activity.platform == "Twitch":
                if activity.url:
                    twitch_nimi = activity.url.split("/")[-1].lower()
                    break
        if twitch_nimi:
            count = await bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
            if count < MAX_CHANNELS:
                await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": twitch_nimi},
                    {"$set": {"nimi": twitch_nimi, "guild_id": interaction.guild.id}}, upsert=True)
                lisatyt += 1
            else: break
    await interaction.followup.send(f"✅ Rooliseuranta valmis! Lisätty {lisatyt} kanavaa. (Yhteiskapasiteetti: {MAX_CHANNELS})")

@bot.tree.command(name="twitch_lisaa", description="Lisää Twitch-kanava")
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    await interaction.response.defer()
    count = await bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
    if count >= MAX_CHANNELS: 
        return await interaction.followup.send(f"❌ Raja {MAX_CHANNELS} täynnä!")
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()},
        {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.followup.send(f"✅ Seurataan: **{nimi}**")

@bot.tree.command(name="poista", description="Poista kanava seurannasta")
async def poista(interaction: discord.Interaction, nimi: str):
    await interaction.response.defer()
    nimi = nimi.lower()
    t = await bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi})
    k = await bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi})
    if t.deleted_count > 0 or k.deleted_count > 0:
        await interaction.followup.send(f"🗑️ Poistettu: **{nimi}**")
    else:
        await interaction.followup.send(f"❓ Kanavaa ei löytynyt listalta.")

async def tarkista_kick_api(nimi):
    url = f"https://kick.com/api/v1/channels/{nimi}"
    async with AsyncSession(impersonate="chrome110") as session:
        try:
            resp = await session.get(url)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("livestream"):
                    ls = data["livestream"]
                    return {"live": True, "user": data["user"]["username"], "title": ls["session_title"], 
                            "url": f"https://kick.com/{nimi}", "game": ls["categories"][0]["name"] if ls["categories"] else "Kick", 
                            "img": data["user"]["profile_pic"], "color": 0x53fc18}
        except: pass
    return {"live": False}

bot.run(DISCORD_TOKEN)
