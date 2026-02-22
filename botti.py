import discord
from discord.ext import commands, tasks
import aiohttp
import os
import threading
import asyncio
from flask import Flask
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
bot = commands.Bot(command_prefix="!", intents=intents)

# Tietokannan alustus virheenkäsittelyllä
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
        nimet = []
        async for doc in cursor:
            nimet.append(doc["nimi"])
        return nimet
    except Exception as e:
        print(f"⚠️ Virhe hakiessa manuaalisia: {e}")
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
    url = f"https://id.twitch.tv/oauth2/token?client_id={TWITCH_ID}&client_secret={TWITCH_SECRET}&grant_type=client_credentials"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url) as resp:
                data = await resp.json()
                return data.get("access_token")
    except Exception as e:
        print(f"⚠️ Virhe Twitch-tokenin haussa: {e}")
        return None

async def tarkista_twitch_api(nimet, token):
    if not nimet or not token: return []
    url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in nimet])
    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as resp:
                data = await resp.json()
                return data.get("data", [])
    except Exception as e:
        print(f"⚠️ Virhe Twitch-API tarkistuksessa: {e}")
        return []

# Flask-palvelin Renderin terveystarkistusta varten
app = Flask(__name__)
@app.route('/')
def home(): return "OK", 200

def run_flask():
    port = int(os.getenv("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# --- KOMENNOT ---

@bot.command()
async def lisaa(ctx, nimi: str):
    if not ctx.author.guild_permissions.administrator: return
    await lisaa_manuaalinen_db(nimi)
    await ctx.send(f"✅ **{nimi}** tallennettu tietokantaan!")

@bot.command()
async def poista(ctx, nimi: str):
    if not ctx.author.guild_permissions.administrator: return
    await poista_manuaalinen_db(nimi)
    await ctx.send(f"🗑️ **{nimi}** poistettu tietokannasta.")

# --- LOOPPI ---

@tasks.loop(seconds=30)
async def stream_check_loop():
    token = await hae_twitch_token()
    manuaaliset_nimet = await hae_manuaaliset_db()
    api_tulokset = await tarkista_twitch_api(manuaaliset_nimet, token)

    for guild in bot.guilds:
        channel = discord.utils.get(guild.text_channels, name=TARGET_CHANNEL_NAME)
        watch_role = discord.utils.get(guild.roles, name=TARGET_ROLE_NAME)
        ping_role = discord.utils.get(guild.roles, name=PING_ROLE_NAME)
        if not channel: continue

        loytyneet_livenä = {}

        if watch_role:
            for m in watch_role.members:
                for act in m.activities:
                    if isinstance(act, discord.Streaming):
                        img = act.assets.get('large_image', '')
                        if img.startswith("twitch:"):
                            img = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{img.replace('twitch:', '')}-1280x720.jpg"
                        loytyneet_livenä[f"discord-{m.id}"] = (act.name, act.game, act.url, img, m.display_name)

        for s in api_tulokset:
            user_login = s['user_login'].lower()
            img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
            loytyneet_livenä[f"api-{user_login}"] = (s['title'], s['game_name'], f"https://twitch.tv/{user_login}", img, s['user_name'])

        for key, info in loytyneet_livenä.items():
            if key not in active_streams:
                emb = discord.Embed(title=info[0], url=info[2], color=discord.Color.purple())
                emb.set_author(name=f"{info[4]} on livenä!")
                emb.add_field(name="Peli", value=info[1])
                emb.set_image(url=info[3])
                try:
                    msg = await channel.send(content=f"{ping_role.mention if ping_role else ''} {info[4]} aloitti!", embed=emb)
                    active_streams[key] = msg.id
                except: pass

        for key in list(active_streams.keys()):
            if key not in loytyneet_livenä:
                try:
                    m_id = active_streams.pop(key)
                    old_msg = await channel.fetch_message(m_id)
                    await old_msg.delete()
                except: pass

@bot.event
async def on_ready():
    print(f"✅ Botti {bot.user} valmis.")
    if not stream_check_loop.is_running():
        stream_check_loop.start()

# --- KÄYNNISTYS ---
if __name__ == "__main__":
    # Käynnistetään Flask omassa säikeessä
    threading.Thread(target=run_flask, daemon=True).start()
    
    # Käynnistetään Discord-botti
    try:
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        print(f"❌ Kriittinen virhe käynnistyksessä: {e}")
