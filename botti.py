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

TARGET_ROLE_NAME = "Striimaajat"
PING_ROLE_NAME = "jäsen"
TARGET_CHANNEL_NAME = "livessä"

# Botin alustus
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None) # Poistetaan oletus-help

# Globaali sessio API-kutsuille
bot.session = None

# Tietokannan alustus
try:
    db_client = AsyncIOMotorClient(MONGO_URL, serverSelectionTimeoutMS=5000)
    db = db_client["terasbot_db"]
    collection = db["manuaaliset_striimaajat"]
except Exception as e:
    print(f"❌ Tietokantavirhe: {e}")

# Muisti: { "tunniste": viesti_id }
active_streams = {}

# --- APUFUNKTIOT ---

async def hae_manuaaliset_db():
    try:
        cursor = collection.find({})
        return [doc["nimi"] async for doc in cursor]
    except Exception as e:
        print(f"⚠️ Virhe hakiessa tietokannasta: {e}")
        return []

async def lisaa_manuaalinen_db(nimi):
    await collection.update_one(
        {"nimi": nimi.lower()}, 
        {"$set": {"nimi": nimi.lower()}}, 
        upsert=True
    )

async def poista_manuaalinen_db(nimi):
    await collection.delete_one({"nimi": nimi.lower()})

async def hae_twitch_token():
    if not bot.session: return None
    url = "https://id.twitch.tv/oauth2/token"
    params = {
        "client_id": TWITCH_ID,
        "client_secret": TWITCH_SECRET,
        "grant_type": "client_credentials"
    }
    try:
        async with bot.session.post(url, params=params) as resp:
            data = await resp.json()
            return data.get("access_token")
    except Exception as e:
        print(f"⚠️ Twitch Token virhe: {e}")
        return None

async def tarkista_twitch_api(nimet, token):
    if not nimet or not token: return []
    url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in nimet])
    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
    try:
        async with bot.session.get(url, headers=headers) as resp:
            data = await resp.json()
            return data.get("data", [])
    except Exception as e:
        print(f"⚠️ Twitch API virhe: {e}")
        return []

# --- KOMENNOT ---

@bot.command()
async def ohje(ctx):
    embed = discord.Embed(title="TeräsBot v2 - Ohjeet", color=0x00ff00)
    embed.add_field(name="!lisaa [nimi]", value="Lisää Twitch-käyttäjän seurantaan (Vain Admin).", inline=False)
    embed.add_field(name="!poista [nimi]", value="Poistaa käyttäjän seurannasta (Vain Admin).", inline=False)
    embed.add_field(name="!lista", value="Näyttää kaikki manuaalisesti seurattavat striimaajat.", inline=False)
    embed.add_field(name="Automaatio", value=f"Botti seuraa myös kaikkia, joilla on **{TARGET_ROLE_NAME}**-rooli ja Streaming-tila päällä.", inline=False)
    await ctx.send(embed=embed)

@bot.command()
async def lista(ctx):
    nimet = await hae_manuaaliset_db()
    if not nimet:
        await ctx.send("Tietokannassa ei ole vielä yhtään seurattavaa striimaajaa.")
        return
    
    lista_str = "\n".join([f"• {n.capitalize()}" for n in nimet])
    embed = discord.Embed(title="Seurattavat Twitch-striimaajat", description=lista_str, color=0x9146FF)
    await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(administrator=True)
async def lisaa(ctx, nimi: str):
    await lisaa_manuaalinen_db(nimi)
    await ctx.send(f"✅ **{nimi}** tallennettu tietokantaan!")

@bot.command()
@commands.has_permissions(administrator=True)
async def poista(ctx, nimi: str):
    await poista_manuaalinen_db(nimi)
    await ctx.send(f"🗑️ **{nimi}** poistettu tietokannasta.")

# --- LOOPPI ---

@tasks.loop(seconds=60)
async def stream_check_loop():
    if not bot.session: return

    token = await hae_twitch_token()
    manuaaliset_nimet = await hae_manuaaliset_db()
    api_tulokset = await tarkista_twitch_api(manuaaliset_nimet, token)

    for guild in bot.guilds:
        channel = discord.utils.get(guild.text_channels, name=TARGET_CHANNEL_NAME)
        watch_role = discord.utils.get(guild.roles, name=TARGET_ROLE_NAME)
        ping_role = discord.utils.get(guild.roles, name=PING_ROLE_NAME)
        if not channel: continue

        loytyneet_livenä = {}

        # 1. Tarkista roolilaiset (Discord Activity)
        if watch_role:
            for m in watch_role.members:
                for act in m.activities:
                    if isinstance(act, discord.Streaming):
                        img = ""
                        if act.assets:
                            large_img = act.assets.get('large_image', '')
                            if large_img.startswith("twitch:"):
                                user = large_img.replace('twitch:', '')
                                img = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{user}-1280x720.jpg"
                        loytyneet_livenä[f"discord-{m.id}"] = (act.name, act.game, act.url, img, m.display_name)

        # 2. Tarkista manuaaliset (Twitch API)
        for s in api_tulokset:
            user_login = s['user_login'].lower()
            img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
            loytyneet_livenä[f"api-{user_login}"] = (s['title'], s['game_name'], f"https://twitch.tv/{user_login}", img, s['user_name'])

        # Viestien hallinta
        for key, info in loytyneet_livenä.items():
            if key not in active_streams:
                emb = discord.Embed(title=info[0], url=info[2], color=0x9146FF)
                emb.set_author(name=f"{info[4]} on livenä!")
                emb.add_field(name="Peli", value=info[1] or "Striimi")
                if info[3]: emb.set_image(url=info[3])
                
                try:
                    content = f"{ping_role.mention} " if ping_role else ""
                    msg = await channel.send(content=f"{content}**{info[4]}** aloitti striimin!", embed=emb)
                    active_streams[key] = msg.id
                except: pass

        # Siivous
        for key in list(active_streams.keys()):
            if key not in loytyneet_livenä:
                try:
                    m_id = active_streams.pop(key)
                    old_msg = await channel.fetch_message(m_id)
                    await old_msg.delete()
                except: pass

@bot.event
async def on_ready():
    if not bot.session:
        bot.session = aiohttp.ClientSession()
    print(f"✅ TeräsBot v2 linjoilla: {bot.user}")
    if not stream_check_loop.is_running():
        stream_check_loop.start()

if __name__ == "__main__":
    try:
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        print(f"🛑 Virhe käynnistyksessä: {e}")
