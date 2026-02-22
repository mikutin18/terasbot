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
        async with bot.session.post(url) as resp:
            data = await resp.json()
            return data.get("access_token")
    except Exception as e:
        print(f"⚠️ Virhe Twitch-tokenin haussa: {e}")
        return None

async def tarkista_twitch_api(nimet, token):
    if not nimet or not token: return []
    # Twitch API sallii max 100 nimeä per kutsu
    url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in nimet])
    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
    try:
        async with bot.session.get(url, headers=headers) as resp:
            data = await resp.json()
            return data.get("data", [])
    except Exception as e:
        print(f"⚠️ Virhe Twitch-API tarkistuksessa: {e}")
        return []

# --- FLASK (Render Health Check) ---
app = Flask(__name__)
@app.route('/')
def home(): return "Bot is running", 200

def run_flask():
    port = int(os.getenv("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# --- KOMENNOT ---

@bot.command()
@commands.has_permissions(administrator=True)
async def lisaa(ctx, nimi: str):
    await lisaa_manuaalinen_db(nimi)
    await ctx.send(f"✅ **{nimi}** lisätty seurantaan!")

@bot.command()
@commands.has_permissions(administrator=True)
async def poista(ctx, nimi: str):
    await poista_manuaalinen_db(nimi)
    await ctx.send(f"🗑️ **{nimi}** poistettu seurannasta.")

# --- LOOPPI ---

@tasks.loop(seconds=60) # 60s on turvallisempi API-rajojen kannalta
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

        # 1. Tarkistetaan Discord-statuksen kautta (Striimaajat-rooli)
        if watch_role:
            for m in watch_role.members:
                for act in m.activities:
                    if isinstance(act, discord.Streaming):
                        # Twitch-pikkukuvan haku jos mahdollista
                        img = ""
                        if act.assets and 'large_image' in act.assets:
                            asset_id = act.assets['large_image']
                            if asset_id.startswith("twitch:"):
                                user_name = asset_id.replace('twitch:', '')
                                img = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{user_name}-1280x720.jpg"
                        
                        loytyneet_livenä[f"discord-{m.id}"] = (act.name, act.game or "Ei peliä", act.url, img, m.display_name)

        # 2. Tarkistetaan Twitch API:n kautta (Manuaaliset)
        for s in api_tulokset:
            u_login = s['user_login'].lower()
            img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
            loytyneet_livenä[f"api-{u_login}"] = (s['title'], s['game_name'], f"https://twitch.tv/{u_login}", img, s['user_name'])

        # Uusien striimien ilmoittaminen
        for key, info in loytyneet_livenä.items():
            if key not in active_streams:
                emb = discord.Embed(title=info[0], url=info[2], color=0x9146FF) # Twitch-violetti
                emb.set_author(name=f"{info[4]} on livenä!")
                emb.add_field(name="Peli", value=info[1])
                if info[3]: emb.set_image(url=info[3])
                
                try:
                    content = f"{ping_role.mention} " if ping_role else ""
                    msg = await channel.send(content=f"{content}**{info[4]}** aloitti striimin!", embed=emb)
                    active_streams[key] = msg.id
                except Exception as e:
                    print(f"Virhe viestin lähetyksessä: {e}")

        # Lopettaneiden striimien poisto (siivous)
        for key in list(active_streams.keys()):
            if key not in loytyneet_livenä:
                msg_id = active_streams.pop(key)
                try:
                    msg = await channel.fetch_message(msg_id)
                    await msg.delete()
                except:
                    pass

@bot.event
async def on_ready():
    if bot.session is None:
        bot.session = aiohttp.ClientSession()
    print(f"✅ Kirjauduttu sisään: {bot.user}")
    if not stream_check_loop.is_running():
        stream_check_loop.start()

# --- KÄYNNISTYS ---
if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    
    try:
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        print(f"❌ Kriittinen virhe: {e}")
