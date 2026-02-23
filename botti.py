import discord
from discord.ext import commands, tasks
import aiohttp
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")

TARGET_ROLE_NAME = "Striimaajat" # Discord-profiilin seurantaan

# Botin alustus
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# Tietokannan alustus
db_client = AsyncIOMotorClient(MONGO_URL)
db = db_client["terasbot_db"]
config_col = db["server_config"]
twitch_col = db["twitch_channels"]
kick_col = db["kick_channels"]

active_streams = {}
bot.session = None

# --- APUFUNKTIOT ---

async def hae_config(guild_id):
    doc = await config_col.find_one({"guild_id": guild_id})
    if not doc:
        return {"channel": "livessä", "role": "jäsen"}
    return doc

async def hae_twitch_token():
    url = "https://id.twitch.tv/oauth2/token"
    params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
    try:
        async with bot.session.post(url, params=params) as resp:
            data = await resp.json()
            return data.get("access_token")
    except: return None

async def tarkista_kick_api(nimi):
    url = f"https://kick.com/api/v1/channels/{nimi}"
    try:
        async with bot.session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                if data.get("livestream"):
                    ls = data["livestream"]
                    return {
                        "live": True, "user": data["user"]["username"],
                        "title": ls["session_title"], "url": f"https://kick.com/{nimi}",
                        "game": ls["categories"][0]["name"] if ls["categories"] else "Kick",
                        "img": data["user"]["profile_pic"]
                    }
    except: pass
    return {"live": False}

# --- KOMENNOT ---

@bot.command()
async def ohje(ctx):
    embed = discord.Embed(title="TeräsBot v2.1 – Ohjeet", color=0x2ecc71)
    embed.add_field(name="Asetukset (Admin)", value="`!aseta_kanava #kanava`\n`!aseta_rooli @rooli`", inline=False)
    embed.add_field(name="💜 Twitch", value="`!twitch_lisaa [nimi]`\n`!twitch_poista [nimi]`", inline=True)
    embed.add_field(name="💚 Kick", value="`!kick_lisaa [nimi]`\n`!kick_poista [nimi]`", inline=True)
    embed.add_field(name="Yleiset", value="`!lista` - Näytä kaikki seurattavat", inline=False)
    await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(administrator=True)
async def aseta_kanava(ctx, kanava: discord.TextChannel):
    await config_col.update_one({"guild_id": ctx.guild.id}, {"$set": {"channel": kanava.name}}, upsert=True)
    await ctx.send(f"✅ Ilmoituskanavaksi asetettu: {kanava.mention}")

@bot.command()
@commands.has_permissions(administrator=True)
async def aseta_rooli(ctx, rooli: discord.Role):
    await config_col.update_one({"guild_id": ctx.guild.id}, {"$set": {"role": rooli.name}}, upsert=True)
    await ctx.send(f"✅ Pingattavaksi rooliksi asetettu: **{rooli.name}**")

@bot.command()
@commands.has_permissions(administrator=True)
async def twitch_lisaa(ctx, nimi: str):
    await twitch_col.update_one({"nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower()}}, upsert=True)
    await ctx.send(f"💜 Twitch-kanava **{nimi}** lisätty seurantaan!")

@bot.command()
@commands.has_permissions(administrator=True)
async def kick_lisaa(ctx, nimi: str):
    await kick_col.update_one({"nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower()}}, upsert=True)
    await ctx.send(f"💚 Kick-kanava **{nimi}** lisätty seurantaan!")

# --- PÄÄLOOPPI ---

@tasks.loop(seconds=60)
async def main_loop():
    if not bot.session: bot.session = aiohttp.ClientSession()
    
    t_token = await hae_twitch_token()
    t_nimet = [doc["nimi"] async for doc in twitch_col.find({})]
    k_nimet = [doc["nimi"] async for doc in kick_col.find({})]
    
    loytyneet = {}

    # 1. Twitch API haku
    if t_token and t_nimet:
        url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in t_nimet])
        headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
        async with bot.session.get(url, headers=headers) as resp:
            data = await resp.json()
            for s in data.get("data", []):
                img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
                loytyneet[f"twitch-{s['user_login']}"] = (s['title'], s['game_name'], f"https://twitch.tv/{s['user_login']}", img, s['user_name'], 0x9146FF)

    # 2. Kick haku
    for knimi in k_nimet:
        res = await tarkista_kick_api(knimi)
        if res["live"]:
            loytyneet[f"kick-{knimi}"] = (res["title"], res["game"], res["url"], res["img"], res["user"], 0x53fc18)

    # Viestien lähetys
    for key, info in loytyneet.items():
        if key not in active_streams:
            for guild in bot.guilds:
                conf = await hae_config(guild.id)
                chan = discord.utils.get(guild.text_channels, name=conf["channel"])
                role = discord.utils.get(guild.roles, name=conf["role"])
                if chan:
                    emb = discord.Embed(title=info[0], url=info[2], color=info[5])
                    emb.set_author(name=f"{info[4]} on livenä!")
                    emb.add_field(name="Peli", value=info[1])
                    if info[3]: emb.set_image(url=info[3])
                    
                    ping = role.mention if role else ""
                    msg = await chan.send(content=f"{ping} **{info[4]}** aloitti striimin!", embed=emb)
                    active_streams[key] = msg.id

    # Siivous
    for key in list(active_streams.keys()):
        if key not in loytyneet:
            try:
                m_id = active_streams.pop(key)
                # Viestin poisto koodattu tänne tarvittaessa
            except: pass

@bot.event
async def on_ready():
    print(f"✅ {bot.user} linjoilla - Kick & Twitch valmiina!")
    if not main_loop.is_running(): main_loop.start()

bot.run(DISCORD_TOKEN)
