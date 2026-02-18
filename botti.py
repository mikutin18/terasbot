import discord
from discord.ext import commands, tasks
import aiohttp
import datetime
import os
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from flask import Flask
from threading import Thread
import asyncio

# ==========================================
# 1. ASETUKSET JA MUUTTUJAT
# ==========================================

# Ladataan ympäristömuuttujat
load_dotenv()

# Haetaan avaimet .env-tiedostosta
TWITCH_CLIENT_ID = os.getenv("TWITCH_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_SECRET")
YT_API_KEY = os.getenv("YT_API_KEY")
DISCORD_BOT_TOKEN = os.getenv("DISCORD_TOKEN")
MONGO_CONNECTION_STRING = os.getenv("MONGO_URL")

# --- TÄRKEÄ: VAIHDA TÄMÄ OMAN PALVELIMESI ROOLI-ID:KSI ---
ROLE_ID = 123456789012345678 

# Tarkistetaan, että kaikki avaimet löytyvät
if not all([TWITCH_CLIENT_ID, TWITCH_CLIENT_SECRET, YT_API_KEY, DISCORD_BOT_TOKEN, MONGO_CONNECTION_STRING]):
    print("VAROITUS: Jokin .env-muuttujista puuttuu! Botti ei ehkä toimi oikein.")

# Botin asetukset
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Tietokantayhteys
mongo_client = AsyncIOMotorClient(MONGO_CONNECTION_STRING)
db = mongo_client["twitch_botti_db"]
asetukset_col = db["asetukset"]
tilat_col = db["tilat"]

# Botin sisäinen muisti
bot.twitch_state = {"token": None, "vanhenee": None}
bot.ensimmainen_kierros = True

# ==========================================
# 2. KEEP-ALIVE (Render/Replit tuki)
# ==========================================
app = Flask('')

@app.route('/')
def home():
    return "Botti on hengissä ja voi hyvin!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True 
    t.start()

# ==========================================
# 3. APUFUNKTIOT (Twitch Token)
# ==========================================
async def hae_uusi_twitch_token(session):
    """Hakee uuden Twitch API -tokenin, jos vanha on vanhentunut."""
    nykyinen_aika = datetime.datetime.now()
    
    # Jos token on voimassa, palautetaan se
    if bot.twitch_state["token"] and bot.twitch_state["vanhenee"]:
        if nykyinen_aika < bot.twitch_state["vanhenee"]:
            return bot.twitch_state["token"]

    # Haetaan uusi token
    url = "https://id.twitch.tv/oauth2/token"
    tiedot = {
        "client_id": TWITCH_CLIENT_ID, 
        "client_secret": TWITCH_CLIENT_SECRET, 
        "grant_type": "client_credentials"
    }
    
    async with session.post(url, data=tiedot) as res:
        if res.status == 200:
            data = await res.json()
            bot.twitch_state["token"] = data["access_token"]
            # Asetetaan vanhenemisaika (vähennetään 60s varmuuden vuoksi)
            bot.twitch_state["vanhenee"] = nykyinen_aika + datetime.timedelta(seconds=data["expires_in"] - 60)
            return bot.twitch_state["token"]
    
    print("❌ Virhe Twitch-tokenin hakemisessa!")
    return None

# ==========================================
# 4. KOMENNOT
# ==========================================

@bot.command(name="ohje")
async def ohje(ctx):
    """Lähettää tyylikkään ohjevalikon."""
    embed = discord.Embed(
        title="📢 Striimibotin Ohjeet",
        description="Botin komennot striimien seurantaan.",
        color=0x9b59b6 # Violetti
    )
    embed.add_field(name="➕ !yt_lisaa [nimi/ID]", value="Lisää YouTube-kanava.\n*Esim: !yt_lisaa Sabaton*", inline=False)
    embed.add_field(name="👾 !twitch_lisaa [nimi]", value="Lisää Twitch-kanava.\n*Esim: !twitch_lisaa shroud*", inline=False)
    embed.add_field(name="🗑️ !yt_poista [nimi]", value="Poista kanava seurannasta.\n*Esim: !yt_poista Sabaton*", inline=False)
    embed.add_field(name="📋 !yt_lista", value="Näytä kaikki seurattavat kanavat.", inline=False)
    embed.set_footer(text="Botti tarkistaa tilat minuutin välein.")
    await ctx.send(embed=embed)

@bot.command(name="yt_lisaa")
async def yt_lisaa(ctx, kanava_nimi: str, kayttaja: discord.Member = None):
    """Lisää YouTube-kanavan ja selvittää automaattisesti ID:n."""
    if not ctx.author.guild_permissions.administrator: 
        return await ctx.send("❌ Vain ylläpitäjät voivat käyttää tätä.")
    
    if kayttaja is None: kayttaja = ctx.author

    await ctx.send(f"🔍 Etsitään YouTube-kanavaa: `{kanava_nimi}`...")

    async with aiohttp.ClientSession() as session:
        puhdas_nimi = kanava_nimi.replace("@", "")
        
        # Päätellään, onko syöte ID (alkaa 'UC' ja on pitkä) vai kanavan nimi
        if puhdas_nimi.startswith("UC") and len(puhdas_nimi) > 10:
            url = f"https://www.googleapis.com/youtube/v3/channels?part=snippet&id={puhdas_nimi}&key={YT_API_KEY}"
        else:
            url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&q={puhdas_nimi}&type=channel&key={YT_API_KEY}"
        
        async with session.get(url) as res:
            data = await res.json()
            if not data.get('items'): 
                return await ctx.send(f"❌ YouTube-kanavaa `{kanava_nimi}` ei löytynyt.")
            
            item = data['items'][0]
            # ID:n haku riippuen siitä, tuliko vastaus search- vai channels-endpointista
            yt_id = item['id']['channelId'] if 'channelId' in item['id'] else item['id']
            oikea_nimi = item['snippet']['title']

    # Tallennetaan tietokantaan
    uusi_seuranta = {
        "nimi": oikea_nimi,
        "yt_id": yt_id,
        "discord_id": kayttaja.id,
        "kanava_id": ctx.channel.id,
        "tyyppi": "youtube"
    }
    
    await asetukset_col.update_one(
        {"_id": ctx.guild.id}, 
        {"$addToSet": {"seurattavat": uusi_seuranta}}, 
        upsert=True
    )
    await ctx.send(f"✅ **{oikea_nimi}** lisätty seurantaan! (Älykäs 24/7-tunnistus päällä)")

@bot.command(name="twitch_lisaa")
async def twitch_lisaa(ctx, kanava_nimi: str, kayttaja: discord.Member = None):
    """Lisää Twitch-kanavan."""
    if not ctx.author.guild_permissions.administrator: 
        return await ctx.send("❌ Vain ylläpitäjät voivat käyttää tätä.")
    if kayttaja is None: kayttaja = ctx.author

    uusi_seuranta = {
        "nimi": kanava_nimi, # Twitchissä nimi toimii ID:nä
        "discord_id": kayttaja.id,
        "kanava_id": ctx.channel.id,
        "tyyppi": "twitch"
    }
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi_seuranta}}, upsert=True)
    await ctx.send(f"✅ Twitch-kanava **{kanava_nimi}** lisätty seurantaan!")

@bot.command(name="yt_poista")
async def yt_poista(ctx, *, haku_nimi: str):
    """Poistaa kanavan osittaisella nimitäsmäyksellä."""
    if not ctx.author.guild_permissions.administrator: 
        return await ctx.send("❌ Vain ylläpitäjät voivat.")
    
    server_doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if not server_doc: return await ctx.send("❌ Ei seurattavia kanavia.")

    # Suodatetaan lista
    uudet_seurattavat = []
    poistettu_nimi = None
    
    for s in server_doc.get("seurattavat", []):
        # Tarkistetaan, löytyykö hakusana kanavan nimestä
        if haku_nimi.lower() in s["nimi"].lower():
            poistettu_nimi = s["nimi"]
            continue # Jätetään lisäämättä uuteen listaan = poistetaan
        uudet_seurattavat.append(s)

    if not poistettu_nimi: 
        return await ctx.send(f"❌ Kanavaa haulla `{haku_nimi}` ei löytynyt.")
    
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"seurattavat": uudet_seurattavat}})
    await ctx.send(f"🗑️ **{poistettu_nimi}** poistettu seurannasta.")

@bot.command(name="yt_lista")
async def yt_lista(ctx):
    """Listaa kaikki kanavat."""
    server_doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if not server_doc or not server_doc.get("seurattavat"): 
        return await ctx.send("📭 Lista on tyhjä.")

    viesti = "**Seurattavat kanavat:**\n"
    for s in server_doc["seurattavat"]:
        tyyppi = "YouTube" if s.get("tyyppi") == "youtube" else "Twitch"
        viesti += f"• **{s['nimi']}** ({tyyppi}) -> <@{s['discord_id']}>\n"
    
    await ctx.send(viesti)

# ==========================================
# 5. TARKISTUSLOOPPI (THE BRAIN)
# ==========================================

@tasks.loop(seconds=60)
async def tarkistuskierros():
    async with aiohttp.ClientSession() as session:
        cursor = asetukset_col.find({})
        kaikki_palvelimet = await cursor.to_list(length=None)
        
        for server_doc in kaikki_palvelimet:
            guild = bot.get_guild(server_doc["_id"])
            if not guild: continue
            role = guild.get_role(ROLE_ID)

            for s in server_doc.get("seurattavat", []):
                try:
                    # Luodaan uniikki ID tilan seurantaan (PalvelinID_KanavaID)
                    tila_id = f"{guild.id}_{s.get('yt_id', s['nimi'])}"
                    tila_doc = await tilat_col.find_one({"_id": tila_id})
                    oli_live = tila_doc["live"] if tila_doc else False
                    
                    on_live = False
                    live_data = {}

                    # --- YOUTUBE TARKISTUS ---
                    if s.get("tyyppi") == "youtube":
                        # 1. Tarkistetaan kanavan "Live Broadcast Content" -tila
                        url = f"https://www.googleapis.com/youtube/v3/channels?part=snippet&id={s['yt_id']}&key={YT_API_KEY}"
                        async with session.get(url) as res:
                            data = await res.json()
                            if data.get('items'):
                                status = data['items'][0]['snippet'].get('liveBroadcastContent', 'none')
                                
                                if status == 'live':
                                    on_live = True
                                    # Jos tila muuttui juuri liveksi, haetaan videon tiedot ilmoitusta varten
                                    if not oli_live:
                                        search_url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&channelId={s['yt_id']}&eventType=live&type=video&key={YT_API_KEY}"
                                        async with session.get(search_url) as s_res:
                                            s_data = await s_res.json()
                                            if s_data.get('items'):
                                                vid = s_data['items'][0]
                                                live_data = {
                                                    "title": vid['snippet']['title'],
                                                    "url": f"https://youtu.be/{vid['id']['videoId']}",
                                                    "thumb": vid['snippet']['thumbnails']['high']['url']
                                                }
                    
                    # --- TWITCH TARKISTUS ---
                    elif s.get("tyyppi") == "twitch":
                        token = await hae_uusi_twitch_token(session)
                        if token:
                            headers = {"Client-ID": TWITCH_CLIENT_ID, "Authorization": f"Bearer {token}"}
                            url = f"https://api.twitch.tv/helix/streams?user_login={s['nimi']}"
                            async with session.get(url, headers=headers) as res:
                                if res.status == 200:
                                    data = await res.json()
                                    if data.get("data"):
                                        on_live = True
                                        stream = data["data"][0]
                                        live_data = {
                                            "title": stream["title"],
                                            "url": f"https://www.twitch.tv/{s['nimi']}",
                                            "thumb": stream["thumbnail_url"].replace("{width}", "1280").replace("{height}", "720")
                                        }

                    # --- TILAN KÄSITTELY (Ilmoitukset ja Roolit) ---
                    member = guild.get_member(s["discord_id"])
                    
                    # TAPAUS 1: Kanava meni LIVEKSI (Offline -> Live)
                    if on_live and not oli_live:
                        # Lähetetään ilmoitus, jos data on onnistuneesti haettu
                        if live_data and not bot.ensimmainen_kierros:
                            kanava = bot.get_channel(s["kanava_id"])
                            if kanava:
                                embed = discord.Embed(title=live_data["title"], url=live_data["url"], color=0x9b59b6)
                                embed.set_author(name=f"{s['nimi']} on nyt LIVESSÄ!")
                                embed.set_image(url=live_data["thumb"])
                                await kanava.send(content=f"🔴 **{s['nimi']}** aloitti striimin! {member.mention if member else ''}", embed=embed)
                        
                        # Lisätään rooli
                        if member and role: 
                            try: await member.add_roles(role)
                            except discord.Forbidden: print(f"Ei oikeuksia lisätä roolia käyttäjälle {member}")
                            except: pass
                        
                        # Päivitetään tietokantaan, että kanava on nyt live
                        await tilat_col.update_one({"_id": tila_id}, {"$set": {"live": True}}, upsert=True)

                    # TAPAUS 2: Kanava meni OFFLINE (Live -> Offline)
                    elif not on_live and oli_live:
                        # Poistetaan rooli
                        if member and role: 
                            try: await member.remove_roles(role)
                            except: pass
                        
                        # Päivitetään tietokanta
                        await tilat_col.update_one({"_id": tila_id}, {"$set": {"live": False}}, upsert=True)
                
                except Exception as e:
                    print(f"⚠️ Virhe tarkistuksessa ({s.get('nimi', 'tuntematon')}): {e}")

    bot.ensimmainen_kierros = False

@bot.event
async def on_ready():
    print(f"✅ Botti kirjautui sisään: {bot.user}")
    print(f"✅ Yhdistetty tietokantaan: {MONGO_CONNECTION_STRING[:15]}...")
    if not tarkistuskierros.is_running():
        tarkistuskierros.start()

# Käynnistys
keep_alive()
bot.run(DISCORD_BOT_TOKEN)
