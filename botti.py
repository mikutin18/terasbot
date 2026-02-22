import discord
from discord.ext import commands, tasks
import aiohttp
import os
import threading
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
bot.session = None

# Tietokanta
db_client = AsyncIOMotorClient(MONGO_URL)
db = db_client["terasbot_db"]
col_manuaaliset = db["manuaaliset_striimaajat"]
col_aktiiviset = db["aktiiviset_viestit"] # Uusi kokoelma viesteille

active_streams = {} # Pidetään myös muistissa nopeuden takia

# --- TIETOKANTAFUNKTIOT ---

async def lataa_aktiiviset_muistiin():
    global active_streams
    active_streams = {}
    async for doc in col_aktiiviset.find({}):
        active_streams[doc["avain"]] = doc["viesti_id"]
    print(f"📥 Ladattu {len(active_streams)} aktiivista striimiä tietokannasta.")

async def tallenna_aktiivinen(avain, viesti_id):
    active_streams[avain] = viesti_id
    await col_aktiiviset.update_one({"avain": avain}, {"$set": {"viesti_id": viesti_id}}, upsert=True)

async def poista_aktiivinen(avain):
    active_streams.pop(avain, None)
    await col_aktiiviset.delete_one({"avain": avain})

# --- TWITCH & FLASK (Samat kuin aiemmin) ---

async def hae_twitch_token():
    url = f"https://id.twitch.tv/oauth2/token?client_id={TWITCH_ID}&client_secret={TWITCH_SECRET}&grant_type=client_credentials"
    async with bot.session.post(url) as resp:
        data = await resp.json()
        return data.get("access_token")

async def tarkista_twitch_api(nimet, token):
    if not nimet or not token: return []
    url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in nimet])
    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
    async with bot.session.get(url, headers=headers) as resp:
        data = await resp.json()
        return data.get("data", [])

app = Flask(__name__)
@app.route('/')
def home(): return "OK", 200

# --- LOOPPI ---

@tasks.loop(seconds=60)
async def stream_check_loop():
    if not bot.session: return
    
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

        # 1. Discord-status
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

        # 2. Twitch API
        for s in api_tulokset:
            u_login = s['user_login'].lower()
            img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
            loytyneet_nykyisin[f"api-{u_login}"] = (s['title'], s['game_name'], f"https://twitch.tv/{u_login}", img, s['user_name'])

        # Uusien lisäys
        for key, info in loytyneet_nykyisin.items():
            if key not in active_streams:
                emb = discord.Embed(title=info[0], url=info[2], color=0x9146FF)
                emb.set_author(name=f"{info[4]} on livenä!")
                emb.add_field(name="Peli", value=info[1])
                if info[3]: emb.set_image(url=info[3])
                
                try:
                    content = f"{ping_role.mention} " if ping_role else ""
                    msg = await channel.send(content=f"{content}**{info[4]}** aloitti!", embed=emb)
                    await tallenna_aktiivinen(key, msg.id)
                except: pass

        # Vanhojen poisto
        for key in list(active_streams.keys()):
            if key not in loytyneet_nykyisin:
                msg_id = active_streams[key]
                try:
                    msg = await channel.fetch_message(msg_id)
                    await msg.delete()
                except: pass
                await poista_aktiivinen(key)

@bot.event
async def on_ready():
    if bot.session is None:
        bot.session = aiohttp.ClientSession()
    
    await lataa_aktiiviset_muistiin() # Tärkeä vaihe!
    
    print(f"✅ Botti linjoilla: {bot.user}")
    if not stream_check_loop.is_running():
        stream_check_loop.start()

if __name__ == "__main__":
    threading.Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.getenv("PORT", 8080))), daemon=True).start()
    bot.run(DISCORD_TOKEN)
