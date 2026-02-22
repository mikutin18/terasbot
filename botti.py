import discord
from discord.ext import commands, tasks
import aiohttp, os, threading, asyncio, datetime
from flask import Flask
from motor.motor_asyncio import AsyncIOMotorClient

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")
ADMIN_LOGI_ID = int(os.getenv("ADMIN_LOGI_ID", 0))

TARGET_ROLE_NAME = "Striimaajat"
PING_ROLE_NAME = "jäsen"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)
bot.session = None

# Tietokantayhteys virheenkäsittelyllä
try:
    db_client = AsyncIOMotorClient(MONGO_URL, serverSelectionTimeoutMS=5000)
    db = db_client["terasbot_v2"]
    col_asetukset = db["guild_settings"]
    col_aktiiviset = db["active_notifications"]
except Exception as e:
    print(f"❌ DB-virhe: {e}")

# --- APUFUNKTIOT ---

async def loki(viesti, tyyppi="info"):
    print(f"[{tyyppi.upper()}] {viesti}")
    if ADMIN_LOGI_ID != 0:
        try:
            ch = bot.get_channel(ADMIN_LOGI_ID) or await bot.fetch_channel(ADMIN_LOGI_ID)
            if ch:
                embed = discord.Embed(description=f"**{tyyppi.upper()}:** {viesti}", color=0x9b59b6 if tyyppi == "info" else 0xe74c3c)
                await ch.send(embed=embed)
        except: pass

async def hae_twitch_token():
    url = "https://id.twitch.tv/oauth2/token"
    params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
    try:
        async with bot.session.post(url, data=params, timeout=15) as res:
            if res.status == 200:
                d = await res.json()
                return d["access_token"]
            return None
    except: return None

# --- PÄÄLOOPPI (Rate Limit -suojattu) ---

@tasks.loop(seconds=120) # Nostettu tarkistusväliä (2min) IP-bännin välttämiseksi
async def tarkistus_looppi():
    if not bot.session or bot.session.closed:
        bot.session = aiohttp.ClientSession()

    try:
        tw_token = await hae_twitch_token()
        if not tw_token:
            print("⚠️ Twitch-token epäonnistui, odotetaan...")
            return

        async for guild_data in col_asetukset.find({}):
            guild = bot.get_guild(guild_data["_id"])
            if not guild: continue
            
            kanava_id = guild_data.get("ilmoituskanava")
            if not kanava_id: continue
            channel = bot.get_channel(kanava_id)
            if not channel: continue

            ping_role = discord.utils.get(guild.roles, name=PING_ROLE_NAME)
            ping = f"{ping_role.mention} " if ping_role else ""

            loytyneet_nykyisin = {}

            # Automaattinen seuranta (Status)
            watch_role = discord.utils.get(guild.roles, name=TARGET_ROLE_NAME)
            if watch_role:
                for m in watch_role.members:
                    for act in m.activities:
                        if isinstance(act, discord.Streaming):
                            img = ""
                            if act.assets and 'large_image' in act.assets:
                                asset_id = act.assets['large_image']
                                if asset_id.startswith("twitch:"):
                                    img = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{asset_id.replace('twitch:', '')}-1280x720.jpg"
                            loytyneet_nykyisin[f"auto-{m.id}"] = (act.name, act.url, img, m.display_name)

            # Ilmoitukset
            for key, info in loytyneet_nykyisin.items():
                avain = f"{guild.id}_{key}"
                aktiivinen = await col_aktiiviset.find_one({"_id": avain})

                if not aktiivinen:
                    emb = discord.Embed(title=info[0], url=info[1], color=0x6441a5)
                    emb.set_author(name=f"{info[3]} on livenä!")
                    if info[2]: emb.set_image(url=info[2])
                    
                    try:
                        await channel.send(content=f"{ping}🔴 **{info[3]}** aloitti striimin!", embed=emb)
                        # Tallennetaan viestin lähetys kantaan (haetaan viimeisin viesti kanavalta)
                        async for message in channel.history(limit=1):
                            await col_aktiiviset.insert_one({"_id": avain, "viesti_id": message.id})
                        await asyncio.sleep(5) # Pakotettu viive ilmoitusten välillä
                    except discord.errors.HTTPException as e:
                        if e.status == 429:
                            print("🚨 Rate limit iski! Odotetaan 10 minuuttia.")
                            await asyncio.sleep(600)
                            return

            # Siivous
            async for doc in col_aktiiviset.find({"_id": {"$regex": f"^{guild.id}"}}):
                tunniste = doc["_id"].replace(f"{guild.id}_", "")
                if tunniste not in loytyneet_nykyisin:
                    try:
                        msg = await channel.fetch_message(doc["viesti_id"])
                        await msg.delete()
                        await asyncio.sleep(2)
                    except: pass
                    await col_aktiiviset.delete_one({"_id": doc["_id"]})

    except Exception as e:
        print(f"🛑 Looppi-virhe: {e}")
        await asyncio.sleep(60)

# --- KÄYNNISTYS ---

app = Flask('')
@app.route('/')
def home(): return "SYSTEM ONLINE", 200

@bot.event
async def on_ready():
    if not bot.session: bot.session = aiohttp.ClientSession()
    print(f"✅ TeräsBot linjoilla: {bot.user}")
    # Käynnistysviive, jotta Renderin verkko stabiloituu
    await asyncio.sleep(10)
    if not tarkistus_looppi.is_running():
        tarkistus_looppi.start()

if __name__ == "__main__":
    threading.Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.getenv("PORT", 8080))), daemon=True).start()
    try:
        bot.run(DISCORD_TOKEN)
    except discord.errors.HTTPException as e:
        if e.status == 429:
            print("❌ KÄYNNISTYS ESTETTY (Rate Limit). Odotetaan 30min ennen uutta yritystä.")
            # Render yrittää uudelleen automaattisesti, mutta tämä lokittaa syyn.
