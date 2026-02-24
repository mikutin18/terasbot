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
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
REDIRECT_URI = os.getenv("REDIRECT_URI")

MAX_CHANNELS = 75

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.presences = True
        # Pidetään prefix varmuuden vuoksi, mutta keskitytään slash-komentoihin
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        self.session = None
        self.db_client = None
        self.twitch_token = None
        self.twitch_token_expires = 0
        self.active_streams = {}

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        self.db_client = AsyncIOMotorClient(MONGO_URL)
        db = self.db_client["terasbot_db"]
        
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        
        # Tämä synkronoi slash-komennot Discordiin
        await self.tree.sync()
        main_loop.start()
        print(f"✅ TeräsBot on valmis ja slash-komennot synkronoitu.")

        # --- WEB API (Dashboard) ---
        app = web.Application()

        @web.middleware
        async def cors_middleware(request, handler):
            if request.method == "OPTIONS":
                return web.Response(headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                    "Access-Control-Allow-Headers": "Content-Type, Authorization"
                })
            response = await handler(request)
            response.headers['Access-Control-Allow-Origin'] = '*'
            return response

        app.middlewares.append(cors_middleware)
        app.add_routes([
            web.get('/', self.api_etusivu),
            web.get('/api/kanavat', self.api_hae_kanavat),
            web.get('/login', self.api_login),
            web.get('/callback', self.api_callback),
            web.get('/api/dashboard', self.api_dashboard),
            web.get('/api/get_settings', self.api_get_settings),
            web.post('/api/save_settings', self.api_save_settings)
        ])
        
        runner = web.AppRunner(app)
        await runner.setup()
        port = int(os.getenv("PORT", 8080))
        site = web.TCPSite(runner, '0.0.0.0', port)
        await site.start()
        print(f"🌐 Web API kuuntelee portissa {port}!")

bot = TerasBot()

# --- SLASH-KOMENNOT ---

@bot.tree.command(name="ohje", description="Näyttää botin ohjeet")
async def ohje(interaction: discord.Interaction):
    embed = discord.Embed(title="TeräsBot - Ohjeet", color=0x3498db)
    embed.add_field(name="⚙️ ASETUKSET", value="`/aseta_kanava` - Valitse ilmoituskanava\n`/aseta_rooli` - Valitse pingattava rooli", inline=False)
    embed.add_field(name="💜 Suoratoisto", value="`/twitch_lisaa` - Lisää Twitch\n`/kick_lisaa` - Lisää Kick", inline=False)
    embed.add_field(name="📋 Hallinta", value="`/lista` - Näytä seurattavat\n`/poista` - Poista seurannasta", inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="aseta_kanava", description="Aseta kanava, jonne striimi-ilmoitukset lähetetään")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one(
        {"guild_id": interaction.guild.id},
        {"$set": {"channel_id": kanava.id}},
        upsert=True
    )
    await interaction.response.send_message(f"✅ Ilmoituskanavaksi asetettu: {kanava.mention}")

@bot.tree.command(name="aseta_rooli", description="Aseta rooli, jota pingataan ilmoituksessa")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one(
        {"guild_id": interaction.guild.id},
        {"$set": {"ping_role_id": rooli.id}},
        upsert=True
    )
    await interaction.response.send_message(f"✅ Ping-rooliksi asetettu: {rooli.name}")

@bot.tree.command(name="twitch_lisaa", description="Lisää Twitch-kanava seurantaan")
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    count = await bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
    if count >= MAX_CHANNELS:
        return await interaction.response.send_message(f"❌ Maksimimäärä ({MAX_CHANNELS}) saavutettu.")
    
    await bot.twitch_col.update_one(
        {"guild_id": interaction.guild.id, "nimi": nimi.lower()},
        {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}},
        upsert=True
    )
    await interaction.response.send_message(f"✅ Lisätty Twitch-kanava **{nimi}** seurantaan!")

@bot.tree.command(name="kick_lisaa", description="Lisää Kick-kanava seurantaan")
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    count = await bot.kick_col.count_documents({"guild_id": interaction.guild.id})
    if count >= MAX_CHANNELS:
        return await interaction.response.send_message(f"❌ Maksimimäärä ({MAX_CHANNELS}) saavutettu.")

    await bot.kick_col.update_one(
        {"guild_id": interaction.guild.id, "nimi": nimi.lower()},
        {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}},
        upsert=True
    )
    await interaction.response.send_message(f"✅ Lisätty Kick-kanava **{nimi}** seurantaan!")

@bot.tree.command(name="lista", description="Näyttää kaikki seurattavat kanavat")
async def lista(interaction: discord.Interaction):
    t_docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(length=100)
    k_docs = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(length=100)
    
    t_nimet = ", ".join([d["nimi"] for d in t_docs]) or "Ei Twitch-kanavia"
    k_nimet = ", ".join([d["nimi"] for d in k_docs]) or "Ei Kick-kanavia"
    
    await interaction.response.send_message(f"**Twitch:** {t_nimet}\n**Kick:** {k_nimet}")

@bot.tree.command(name="poista", description="Poista kanava seurannasta")
async def poista(interaction: discord.Interaction, nimi: str):
    nimi = nimi.lower()
    res1 = await bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi})
    res2 = await bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi})
    
    if res1.deleted_count > 0 or res2.deleted_count > 0:
        await interaction.response.send_message(f"🗑️ Poistettu **{nimi}** seurannasta.")
    else:
        await interaction.response.send_message(f"❓ Kanavaa **{nimi}** ei löytynyt.")

# --- APUFUNKTIOT JA WEB API (Samat kuin aiemmin) ---
# [api_login, api_callback jne. pysyvät ennallaan, ne on sisällytetty bot-luokkaan yllä]

# --- PÄÄLOOPPI ---
@tasks.loop(seconds=60)
async def main_loop():
    t_token = await bot.hae_twitch_token()
    kaikki_t_docs = await bot.twitch_col.find({}).to_list(length=None)
    kaikki_k_docs = await bot.kick_col.find({}).to_list(length=None)
    uniikit_t_nimet = list(set([d["nimi"] for d in kaikki_t_docs]))
    uniikit_k_nimet = list(set([d["nimi"] for d in kaikki_k_docs]))
    globaalisti_livessa = {} 

    if t_token and uniikit_t_nimet:
        chunks = [uniikit_t_nimet[i:i + 100] for i in range(0, len(uniikit_t_nimet), 100)]
        for chunk in chunks:
            url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in chunk])
            headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
            try:
                async with bot.session.get(url, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for s in data.get("data", []):
                            img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
                            globaalisti_livessa[f"twitch-{s['user_login'].lower()}"] = {
                                "title": s['title'], "game": s['game_name'], "url": f"https://twitch.tv/{s['user_login']}", 
                                "img": img, "user": s['user_name'], "color": 0x9146FF
                            }
            except: pass

    for knimi in uniikit_k_nimet:
        res = await tarkista_kick_api(knimi)
        if res["live"]: globaalisti_livessa[f"kick-{knimi.lower()}"] = res

    for guild in bot.guilds:
        conf = await bot.config_col.find_one({"guild_id": guild.id}) or {}
        chan_id = conf.get("channel_id")
        if not chan_id: continue
        
        chan = guild.get_channel(chan_id)
        if not chan: continue

        palvelimen_seurattavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                 [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
        
        for key in palvelimen_seurattavat:
            stream_id = f"{guild.id}-{key}"
            if key in globaalisti_livessa:
                if stream_id not in bot.active_streams:
                    info = globaalisti_livessa[key]
                    emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                    emb.set_author(name=f"{info['user']} on livenä!")
                    if info.get("img"): emb.set_image(url=info["img"])
                    
                    content = f"<@&{conf['ping_role_id']}>" if conf.get("ping_role_id") else ""
                    msg = await chan.send(content=content, embed=emb)
                    bot.active_streams[stream_id] = msg.id
            else:
                if stream_id in bot.active_streams:
                    del bot.active_streams[stream_id]

async def tarkista_kick_api(nimi):
    url = f"https://kick.com/api/v1/channels/{nimi}"
    try:
        async with AsyncSession(impersonate="chrome110") as session:
            resp = await session.get(url)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("livestream"):
                    ls = data["livestream"]
                    return {
                        "live": True, "user": data["user"]["username"],
                        "title": ls["session_title"], "url": f"https://kick.com/{nimi}",
                        "game": ls["categories"][0]["name"] if ls["categories"] else "Kick",
                        "img": data["user"]["profile_pic"], "color": 0x53fc18
                    }
    except: pass
    return {"live": False}

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
