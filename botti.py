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

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Alustetaan muuttujat, jotta ne ovat olemassa vaikka DB-yhteys viivästyisi
bot.session = None
active_streams = {}

# Tietokanta virheen käsittelyllä
try:
    db_client = AsyncIOMotorClient(MONGO_URL, serverSelectionTimeoutMS=5000)
    db = db_client["terasbot_db"]
    col_manuaaliset = db["manuaaliset_striimaajat"]
    col_aktiiviset = db["aktiiviset_viestit"]
except Exception as e:
    print(f"❌ Kriittinen virhe tietokantayhteydessä: {e}")

# --- TIETOKANTAFUNKTIOT ---

async def lataa_aktiiviset_muistiin():
    global active_streams
    try:
        active_streams = {}
        async for doc in col_aktiiviset.find({}):
            active_streams[doc["avain"]] = doc["viesti_id"]
        print(f"📥 Ladattu {len(active_streams)} aktiivista striimiä tietokannasta.")
    except Exception as e:
        print(f"⚠️ Virhe ladattaessa aktiivisia striimejä: {e}")

async def tallenna_aktiivinen(avain, viesti_id):
    active_streams[avain] = viesti_id
    try:
        await col_aktiiviset.update_one({"avain": avain}, {"$set": {"viesti_id": viesti_id}}, upsert=True)
    except Exception as e:
        print(f"⚠️ Virhe tallennettaessa kantaan: {e}")

async def poista_aktiivinen(avain):
    active_streams.pop(avain, None)
    try:
        await col_aktiiviset.delete_one({"avain": avain})
    except Exception as e:
        print(f"⚠️ Virhe poistettaessa kannasta: {e}")

# --- TWITCH API ---

async def hae_twitch_token():
    url = f"https://id.twitch.tv/oauth2/token?client_id={TWITCH_ID}&client_secret={TWITCH_SECRET}&grant_type=client_credentials"
    try:
        async with bot.session.post(url, timeout=10) as resp:
            if resp.status == 200:
                data = await resp.json()
                return data.get("access_token")
            else:
                print(f"❌ Twitch Token Virhe: {resp.status}")
                return None
    except Exception as e:
        print(f"⚠️ Twitch API yhteysvirhe: {e}")
        return None

async def tarkista_twitch_api(nimet, token):
    if not nimet or not token: return []
    url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in nimet])
    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
    try:
        async with bot.session.get(url, headers=headers, timeout=10) as resp:
            if resp.status == 200:
                data = await resp.json()
                return data.get("data", [])
            return []
    except Exception as e:
        print(f"⚠️ Twitch Stream tarkistusvirhe: {e}")
        return []

# --- FLASK (Health Check) ---
app = Flask(__name__)
@app.route('/')
def home(): return "Bot is alive!", 200

# --- LOOPPI ---

@tasks.loop(seconds=60)
async def stream_check_loop():
    if not bot.session or bot.session.closed:
        bot.session = aiohttp.ClientSession()

    try:
        token = await hae_twitch_token()
        manuaaliset_cursor = col_manuaaliset.find({})
        manuaaliset_nimet = [doc["nimi"] async for doc in manuaaliset_cursor]
        api_tulokset = await tarkista_twitch_api(manuaaliset_nimet, token)

        for guild in bot.guilds:
            channel = discord.utils.get(guild.text_channels, name=TARGET_CHANNEL_NAME)
            watch_role = discord.utils.get(guild.roles, name=TARGET_ROLE_NAME)
            ping_role = discord.utils.get(guild.roles, name=PING_ROLE_NAME)
            if not channel: continue

            loytyneet_nykyisin = {}

            # 1. Discord Presence-tarkistus
            if watch_role:
                for m in watch_role.members:
                    for act in m.activities:
                        if isinstance(act, discord.Streaming):
                            img = ""
                            if act.assets and 'large_image' in act.assets:
                                asset_id = act.assets['large_image']
                                if asset_id.startswith("twitch:"):
                                    img = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{asset_id.replace('twitch:', '')}-1280x720.jpg"
                            loytyneet_nykyisin[f"discord-{m.id}"] = (act.name, act.game or "Striimi", act.url, img, m.display_name)

            # 2. Twitch API-tarkistus
            for s in api_tulokset:
                u_login = s['user_login'].lower()
                img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
                loytyneet_nykyisin[f"api-{u_login}"] = (s['title'], s['game_name'], f"https://twitch.tv/{u_login}", img, s['user_name'])

            # Uusien striimien ilmoitus
            for key, info in loytyneet_nykyisin.items():
                if key not in active_streams:
                    emb = discord.Embed(title=info[0], url=info[2], color=0x9146FF)
                    emb.set_author(name=f"{info[4]} on livenä!")
                    emb.add_field(name="Peli", value=info[1])
                    if info[3]: emb.set_image(url=info[3])
                    
                    try:
                        content = f"{ping_role.mention} " if ping_role else ""
                        msg = await channel.send(content=f"{content}**{info[4]}** aloitti striimin!", embed=emb)
                        await tallenna_aktiivinen(key, msg.id)
                    except Exception as e:
                        print(f"❌ Viestin lähetysvirhe: {e}")

            # Lopettaneiden poisto
            for key in list(active_streams.keys()):
                if key not in loytyneet_nykyisin:
                    msg_id = active_streams[key]
                    try:
                        msg = await channel.fetch_message(msg_id)
                        await msg.delete()
                    except discord.NotFound:
                        pass # Viesti on jo poistettu
                    except Exception as e:
                        print(f"⚠️ Viestin poistovirhe: {e}")
                    
                    await poista_aktiivinen(key)
    except Exception as e:
        print(f"🛑 Virhe loopissa: {e}")

@bot.event
async def on_ready():
    if bot.session is None or bot.session.closed:
        bot.session = aiohttp.ClientSession()
    
    await lataa_aktiiviset_muistiin()
    
    print(f"✅ Botti linjoilla: {bot.user}")
    if not stream_check_loop.is_running():
        stream_check_loop.start()

# --- KÄYNNISTYS ---
if __name__ == "__main__":
    # Flask omassa säikeessä
    threading.Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.getenv("PORT", 8080))), daemon=True).start()
    
    try:
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        print(f"❌ Kriittinen virhe käynnistyksessä: {e}")
