import discord
from discord.ext import commands, tasks
import aiohttp
import datetime
import os
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from flask import Flask
from threading import Thread

# --- ASETUKSET ---
load_dotenv()
TWITCH_CLIENT_ID = os.getenv("TWITCH_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_SECRET")
YT_API_KEY = os.getenv("YT_API_KEY")
DISCORD_BOT_TOKEN = os.getenv("DISCORD_TOKEN")
MONGO_CONNECTION_STRING = os.getenv("MONGO_URL")

ROLE_ID = 123456789012345678  # VAIHDA: Striimaajat-roolin ID

# --- KEEP-ALIVE (Render/Replit tuki) ---
app = Flask('')
@app.route('/')
def home(): return "Botti on hengissä!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True 
    t.start()

# --- BOTIN ALUSTUS ---
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)

mongo_client = AsyncIOMotorClient(MONGO_CONNECTION_STRING)
db = mongo_client["twitch_botti_db"]
asetukset_col = db["asetukset"]
tilat_col = db["tilat"]

bot.twitch_state = {"token": None, "vanhenee": None}
bot.ensimmainen_kierros = True

# --- APUFUNKTIOT ---

async def hae_uusi_twitch_token(session):
    nykyinen_aika = datetime.datetime.now()
    if bot.twitch_state["token"] and bot.twitch_state["vanhenee"]:
        if nykyinen_aika < bot.twitch_state["vanhenee"]:
            return bot.twitch_state["token"]
    url = "https://id.twitch.tv/oauth2/token"
    tiedot = {"client_id": TWITCH_CLIENT_ID, "client_secret": TWITCH_CLIENT_SECRET, "grant_type": "client_credentials"}
    async with session.post(url, data=tiedot) as res:
        if res.status == 200:
            data = await res.json()
            bot.twitch_state["token"] = data["access_token"]
            bot.twitch_state["vanhenee"] = nykyinen_aika + datetime.timedelta(seconds=data["expires_in"] - 60)
            return bot.twitch_state["token"]
    return None

# --- KOMENNOT ---

@bot.command(name="yt_lisaa")
async def yt_lisaa(ctx, kanava_nimi: str, kayttaja: discord.Member = None):
    """Lisää YouTube-kanavan seurantaan ja hakee tarvittavat ID-tiedot automaattisesti."""
    if not ctx.author.guild_permissions.administrator:
        return await ctx.send("❌ Vain ylläpitäjät voivat käyttää tätä komentoa.")
    
    if kayttaja is None:
        kayttaja = ctx.author

    await ctx.send(f"🔍 Etsitään YouTube-kanavaa: `{kanava_nimi}`...")

    async with aiohttp.ClientSession() as session:
        # 1. Haetaan kanavan ID ja nimi
        puhdas_nimi = kanava_nimi.replace("@", "")
        # Jos syötettiin suoraan ID (alkaa UC), käytetään sitä, muuten haetaan nimellä
        if puhdas_nimi.startswith("UC") and len(puhdas_nimi) > 10:
            search_url = f"https://www.googleapis.com/youtube/v3/channels?part=snippet&id={puhdas_nimi}&key={YT_API_KEY}"
        else:
            search_url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&q={puhdas_nimi}&type=channel&key={YT_API_KEY}"
        
        async with session.get(search_url) as res:
            search_data = await res.json()
            if not search_data.get('items'):
                return await ctx.send(f"❌ YouTube-kanavaa `{kanava_nimi}` ei löytynyt.")
            
            item = search_data['items'][0]
            if 'channelId' in item['id']: # Search-tuloksesta
                yt_id = item['id']['channelId']
            else: # Channels-tuloksesta (suora ID)
                yt_id = item['id']
            
            oikea_nimi = item['snippet']['title']

        # 2. Haetaan Uploads-soittolistan ID (tärkeä optimointia varten)
        content_url = f"https://www.googleapis.com/youtube/v3/channels?part=contentDetails&id={yt_id}&key={YT_API_KEY}"
        async with session.get(content_url) as res:
            content_data = await res.json()
            uploads_playlist = content_data['items'][0]['contentDetails']['relatedPlaylists']['uploads']

    # 3. Tallennetaan tietokantaan
    uusi_seuranta = {
        "nimi": oikea_nimi,
        "yt_id": yt_id,
        "uploads_id": uploads_playlist,
        "discord_id": kayttaja.id,
        "kanava_id": ctx.channel.id,
        "tyyppi": "youtube"
    }
    
    await asetukset_col.update_one(
        {"_id": ctx.guild.id}, 
        {"$addToSet": {"seurattavat": uusi_seuranta}}, 
        upsert=True
    )
    
    await ctx.send(f"✅ **{oikea_nimi}** lisätty seurantaan! Ilmoitukset tulevat tälle kanavalle ja linkitetään käyttäjään {kayttaja.mention}.")

@bot.command(name="yt_poista")
async def yt_poista(ctx, *, haku_nimi: str):
    """Poistaa YouTube-kanavan seurannasta (osa nimestä riittää)."""
    if not ctx.author.guild_permissions.administrator: 
        return await ctx.send("❌ Vain ylläpitäjät voivat käyttää tätä komentoa.")

    server_doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if not server_doc or not server_doc.get("seurattavat"):
        return await ctx.send("❌ Tällä palvelimella ei ole seurattavia kanavia.")

    uudet_seurattavat = []
    poistettu_nimi = None
    
    # Käydään lista läpi ja etsitään vastaavuutta
    for s in server_doc.get("seurattavat", []):
        # Poistetaan jos nimi täsmää TAI jos hakusana löytyy nimestä (esim. "Topic" löytyy "Sabaton - Topic":sta)
        if s["nimi"].lower() == haku_nimi.lower() or haku_nimi.lower() in s["nimi"].lower():
            poistettu_nimi = s["nimi"]
            continue # Jätetään tämä lisäämättä uuteen listaan (eli poistetaan)
        uudet_seurattavat.append(s)

    if not poistettu_nimi:
        return await ctx.send(f"❌ Kanavaa hakusanalla `{haku_nimi}` ei löytynyt.")

    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"seurattavat": uudet_seurattavat}})
    await ctx.send(f"🗑️ **{poistettu_nimi}** poistettu seurannasta.")

@bot.command(name="yt_lista")
async def yt_lista(ctx):
    """Listaa kaikki seurannassa olevat kanavat."""
    server_doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if not server_doc or not server_doc.get("seurattavat"):
        return await ctx.send("📭 Seurantalista on tyhjä.")

    viesti = "**Seurattavat kanavat:**\n"
    for s in server_doc["seurattavat"]:
        tyyppi = "YouTube" if s.get("tyyppi") == "youtube" else "Twitch"
        viesti += f"• **{s['nimi']}** ({tyyppi}) -> Linkitetty: <@{s['discord_id']}>\n"
    
    await ctx.send(viesti)

# --- TARKISTUSLOOPPI ---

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
                    tila_id = f"{guild.id}_{s.get('yt_id', s['nimi'])}"
                    tila_doc = await tilat_col.find_one({"_id": tila_id})
                    oli_live = tila_doc["live"] if tila_doc else False
                    
                    on_live = False
                    live_data = {}

                    if s.get("tyyppi") == "youtube":
                        # Käytetään playlistItems-hakuja kiintiön säästämiseksi
                        url = f"https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId={s['uploads_id']}&maxResults=1&key={YT_API_KEY}"
                        async with session.get(url) as res:
                            if res.status == 200:
                                data = await res.json()
                                if data.get('items'):
                                    video_id = data['items'][0]['snippet']['resourceId']['videoId']
                                    
                                    # Varmistetaan onko video oikeasti LIVE
                                    check_url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet,liveStreamingDetails&id={video_id}&key={YT_API_KEY}"
                                    async with session.get(check_url) as c_res:
                                        v_data = await c_res.json()
                                        if v_data.get('items'):
                                            v_item = v_data['items'][0]
                                            # Jos liveStreamingDetails löytyy ja loppuaikaa ei ole, se on käynnissä
                                            if v_item.get('liveStreamingDetails') and 'actualStartTime' in v_item['liveStreamingDetails'] and 'actualEndTime' not in v_item['liveStreamingDetails']:
                                                on_live = True
                                                live_data = {
                                                    "title": v_item['snippet']['title'],
                                                    "url": f"https://youtu.be/{video_id}",
                                                    "thumb": v_item['snippet']['thumbnails']['high']['url']
                                                }

                    member = guild.get_member(s["discord_id"])
                    
                    if on_live and not oli_live:
                        if not bot.ensimmainen_kierros:
                            kanava = bot.get_channel(s["kanava_id"])
                            if kanava:
                                embed = discord.Embed(title=live_data["title"], url=live_data["url"], color=0xff0000)
                                embed.set_author(name=f"{s['nimi']} on nyt LIVESSÄ YouTubessa!")
                                embed.set_image(url=live_data["thumb"])
                                await kanava.send(content=f"🔴 **{s['nimi']}** aloitti striimin!", embed=embed)
                            
                            if member and role: 
                                try: await member.add_roles(role)
                                except: pass
                        await tilat_col.update_one({"_id": tila_id}, {"$set": {"live": True}}, upsert=True)

                    elif not on_live and oli_live:
                        if member and role: 
                            try: await member.remove_roles(role)
                            except: pass
                        await tilat_col.update_one({"_id": tila_id}, {"$set": {"live": False}}, upsert=True)
                
                except Exception as e:
                    print(f"⚠️ Virhe YouTube-tarkistuksessa ({s['nimi']}): {e}")

    bot.ensimmainen_kierros = False

@bot.event
async def on_ready():
    print(f"✅ Botti linjoilla: {bot.user}")
    if not tarkistuskierros.is_running():
        tarkistuskierros.start()

keep_alive()
bot.run(DISCORD_BOT_TOKEN)
