import discord
from discord.ext import commands, tasks
import aiohttp
import os
from motor.motor_asyncio import AsyncIOMotorClient

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")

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

# --- APUFUNKTIOT ---

async def hae_config(guild_id):
    doc = await config_col.find_one({"guild_id": guild_id})
    if not doc:
        return {"channel": "livessä", "role": "jäsen"}
    return doc

async def tarkista_kick_api(session, nimi):
    # Kickillä ei ole virallista APIa, käytetään yleistä tarkistusreittiä
    url = f"https://kick.com/api/v1/channels/{nimi}"
    try:
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                if data.get("livestream"):
                    ls = data["livestream"]
                    return {
                        "live": True,
                        "user": data["user"]["username"],
                        "title": ls["session_title"],
                        "game": ls["categories"][0]["name"] if ls["categories"] else "Kick",
                        "url": f"https://kick.com/{nimi}",
                        "img": data["user"]["profile_pic"]
                    }
    except: pass
    return {"live": False}

# --- KOMENNOT ---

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

@bot.command()
async def lista(ctx):
    t_nimet = [doc["nimi"] async for doc in twitch_col.find({})]
    k_nimet = [doc["nimi"] async for doc in kick_col.find({})]
    
    emb = discord.Embed(title="Seurattavat kanavat", color=0x2ecc71)
    if t_nimet: emb.add_field(name="💜 Twitch", value="\n".join(t_nimet), inline=True)
    if k_nimet: emb.add_field(name="💚 Kick", value="\n".join(k_nimet), inline=True)
    await ctx.send(embed=emb)

# --- LOOPPI ---

@tasks.loop(seconds=60)
async def main_loop():
    if not bot.session: bot.session = aiohttp.ClientSession()
    
    twitch_nimet = [doc["nimi"] async for doc in twitch_col.find({})]
    kick_nimet = [doc["nimi"] async for doc in kick_col.find({})]
    
    # Twitch Token ja haku (kuten aiemmin)
    # ... (Twitch-logiikka) ...

    # Kick-tarkistus
    for knimi in kick_nimet:
        res = await tarkista_kick_api(bot.session, knimi)
        if res["live"]:
            key = f"kick-{knimi}"
            if key not in active_streams:
                for guild in bot.guilds:
                    conf = await hae_config(guild.id)
                    chan = discord.utils.get(guild.text_channels, name=conf["channel"])
                    role = discord.utils.get(guild.roles, name=conf["role"])
                    if chan:
                        emb = discord.Embed(title=res["title"], url=res["url"], color=0x53fc18)
                        emb.set_author(name=f"{res['user']} on Kick-livenä!")
                        emb.add_field(name="Kategoria", value=res["game"])
                        if res["img"]: emb.set_image(url=res["img"])
                        
                        ping = role.mention if role else ""
                        msg = await chan.send(content=f"{ping} **{res['user']}** aloitti striimin!", embed=emb)
                        active_streams[key] = msg.id

@bot.event
async def on_ready():
    print(f"✅ {bot.user} Online - Järjestelmä valmis.")
    main_loop.start()

bot.run(DISCORD_TOKEN)
