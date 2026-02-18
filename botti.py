import discord
from discord.ext import commands, tasks
import aiohttp
import datetime
import os
import re
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from flask import Flask
from threading import Thread
import asyncio

# ==========================================
# 1. ASETUKSET
# ==========================================
load_dotenv()

TWITCH_CLIENT_ID = os.getenv("TWITCH_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_SECRET")
YT_API_KEY = os.getenv("YT_API_KEY")
DISCORD_BOT_TOKEN = os.getenv("DISCORD_TOKEN")
MONGO_CONNECTION_STRING = os.getenv("MONGO_URL")

ROLE_ID = 123456789012345678 # <--- VAIHDA TÄMÄ

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

mongo_client = AsyncIOMotorClient(MONGO_CONNECTION_STRING)
db = mongo_client["twitch_botti_db"]
asetukset_col = db["asetukset"]
tilat_col = db["tilat"]

bot.twitch_state = {"token": None, "vanhenee": None}

# ==========================================
# 2. SERVERI
# ==========================================
app = Flask('')
@app.route('/')
def home(): return "Botti on hengissä!"
def run_flask(): app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))
def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True 
    t.start()

# ==========================================
# 3. APUFUNKTIOT
# ==========================================
async def hae_uusi_twitch_token(session):
    nykyinen_aika = datetime.datetime.now()
    if bot.twitch_state["token"] and bot.twitch_state["vanhenee"]:
        if nykyinen_aika < bot.twitch_state["vanhenee"]: return bot.twitch_state["token"]
    url = "https://id.twitch.tv/oauth2/token"
    tiedot = {"client_id": TWITCH_CLIENT_ID, "client_secret": TWITCH_CLIENT_SECRET, "grant_type": "client_credentials"}
    async with session.post(url, data=tiedot) as res:
        if res.status == 200:
            data = await res.json()
            bot.twitch_state["token"] = data["access_token"]
            bot.twitch_state["vanhenee"] = nykyinen_aika + datetime.timedelta(seconds=data["expires_in"] - 60)
            return bot.twitch_state["token"]
    return None

# ==========================================
# 4. KOMENNOT
# ==========================================

@bot.command(name="ohje")
async def ohje(ctx):
    embed = discord.Embed(title="📢 Striimibotin Ohjeet", description="Komennot:", color=0x9b59b6)
    embed.add_field(name="➕ !yt_lisaa [nimi/ID]", value="Lisää YouTube-kanava.", inline=False)
    embed.add_field(name="👾 !twitch_lisaa [nimi]", value="Lisää Twitch-kanava.", inline=False)
    embed.add_field(name="🗑️ !yt_poista [nimi]", value="Poista kanava.", inline=False)
    embed.add_field(name="📋 !yt_lista", value="Listaa kanavat.", inline=False)
    embed.add_field(name="🔧 !yt_debug [nimi]", value="Testaa 'Streams'-välilehden luku.", inline=False)
    await ctx.send(embed=embed)

@bot.command(name="yt_debug")
async def yt_debug(ctx, *, haku_nimi: str):
    """Diagnostiikkatyökalu: Testaa 'Streams' välilehden + Evästeet."""
    if not ctx.author.guild_permissions.administrator: return await ctx.send("❌ Vain ylläpitäjät.")
    
    await ctx.send(f"🕵️ Suoritetaan 'Streams Tab + Cookies' -testi haulle `{haku_nimi}`...")
    
    server_doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    kohde_kanava = None
    if server_doc:
        for s in server_doc.get("seurattavat", []):
            if haku_nimi.lower() in s["nimi"].lower():
                kohde_kanava = s
                break
    
    if not kohde_kanava:
        return await ctx.send(f"❌ Kanavaa ei löytynyt botin seurannasta.")

    yt_id = kohde_kanava.get("yt_id", kohde_kanava["nimi"])
    # Kohde: Live-välilehti
    test_url = f"https://www.youtube.com/channel/{yt_id}/streams"
    
    await ctx.send(f"🔗 Luetaan sivua: `{test_url}`\n🍪 Käytetään 'CONSENT'-evästettä...")

    # Evästeet ja Headerit huijausta varten
    cookies = {'CONSENT': 'YES+cb.20210328-17-p0.en+FX+419'}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.get(test_url, headers=headers, cookies=cookies) as res:
            html = await res.text()
            
            # Etsitään JSON-koodista merkintää "LIVE" badgestä
            if '"style":"BADGE_STYLE_TYPE_LIVE"' in html or '"text":"LIVE"' in html:
                await ctx.send(f"✅ **LÖYTYI!** Sivulta löytyi 'LIVE' -merkintä.")
                
                # Pakotetaan ilmoitus
                kanava = bot.get_channel(kohde_kanava["kanava_id"])
                live_data = {
                    "title": f"🔴 {kohde_kanava['nimi']} on LIVESSÄ (DEBUG)",
                    "url": f"https://www.youtube.com/channel/{yt_id}/live",
                    "thumb": "https://i.ytimg.com/vi/Dummy/hqdefault.jpg" # Emme välttämättä saa thumbia tällä tavalla, mutta ilmoitus on pääasia
                }
                
                if kanava:
                    embed = discord.Embed(title=live_data["title"], url=live_data["url"], color=0x9b59b6)
                    embed.set_author(name=f"{kohde_kanava['nimi']} aloitti striimin!")
                    embed.set_description("Havaittu 'Streams'-välilehden kautta.")
                    await kanava.send(content=f"🔴 **DEBUG-TESTI:** Kanava on livenä!", embed=embed)
            else:
                await ctx.send("⚪ Sivulta EI löytynyt 'LIVE' -merkintää. Joko kanava on offline, tai YouTube on muuttanut koodia taas.")

@bot.command(name="yt_lisaa")
async def yt_lisaa(ctx, kanava_nimi: str, kayttaja: discord.Member = None):
    if not ctx.author.guild_permissions.administrator: return await ctx.send("❌ Vain ylläpitäjät.")
    if kayttaja is None: kayttaja = ctx.author
    await ctx.send(f"🔍 Etsitään: `{kanava_nimi}`...")
    
    async with aiohttp.ClientSession() as session:
        puhdas_nimi = kanava_nimi.replace("@", "")
        if puhdas_nimi.startswith("UC") and len(puhdas_nimi) > 10:
            url = f"https://www.googleapis.com/youtube/v3/channels?part=snippet&id={puhdas_nimi}&key={YT_API_KEY}"
        else:
            url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&q={puhdas_nimi}&type=channel&key={YT_API_KEY}"
            
        async with session.get(url) as res:
            data = await res.json()
            if not data.get('items'): return await ctx.send(f"❌ Ei löytynyt: `{kanava_nimi}`")
            item = data['items'][0]
            yt_id = item['id']['channelId'] if 'channelId' in item['id'] else item['id']
            oikea_nimi = item['snippet']['title']

    uusi_seuranta = {"nimi": oikea_nimi, "yt_id": yt_id, "discord_id": kayttaja.id, "kanava_id": ctx.channel.id, "tyyppi": "youtube"}
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi_seuranta}}, upsert=True)
    tila_id = f"{ctx.guild.id}_{yt_id}"
    await tilat_col.delete_one({"_id": tila_id})
    await ctx.send(f"✅ **{oikea_nimi}** lisätty! 'Streams'-skannaus aktivoitu.")

@bot.command(name="twitch_lisaa")
async def twitch_lisaa(ctx, kanava_nimi: str, kayttaja: discord.Member = None):
    if not ctx.author.guild_permissions.administrator: return await ctx.send("❌ Vain ylläpitäjät.")
    if kayttaja is None: kayttaja = ctx.author
    uusi_seuranta = {"nimi": kanava_nimi, "discord_id": kayttaja.id, "kanava_id": ctx.channel.id, "tyyppi": "twitch"}
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi_seuranta}}, upsert=True)
    await tilat_col.delete_one({"_id": f"{ctx.guild.id}_{kanava_nimi}"})
    await ctx.send(f"✅ Twitch **{kanava_nimi}** lisätty!")

@bot.command(name="yt_poista")
async def yt_poista(ctx, *, haku_nimi: str):
    if not ctx.author.guild_permissions.administrator: return await ctx.send("❌ Vain ylläpitäjät.")
    server_doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if not server_doc: return await ctx.send("❌ Ei kanavia.")
    uudet_seurattavat = []
    poistettu_nimi = None
    poistettu_id = None
    for s in server_doc.get("seurattavat", []):
        if haku_nimi.lower() in s["nimi"].lower():
            poistettu_nimi = s["nimi"]
            poistettu_id = s.get("yt_id", s["nimi"])
            continue 
        uudet_seurattavat.append(s)
    if not poistettu_nimi: return await ctx.send(f"❌ Ei löytynyt haulla `{haku_nimi}`.")
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"seurattavat": uudet_seurattavat}})
    if poistettu_id: await tilat_col.delete_one({"_id": f"{ctx.guild.id}_{poistettu_id}"})
    await ctx.send(f"🗑️ **{poistettu_nimi}** poistettu.")

@bot.command(name="yt_lista")
async def yt_lista(ctx):
    server_doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if not server_doc or not server_doc.get("seurattavat"): return await ctx.send("📭 Tyhjä lista.")
    viesti = "**Seurattavat kanavat:**\n"
    for s in server_doc["seurattavat"]:
        tyyppi = "YT" if s.get("tyyppi") == "youtube" else "Twitch"
        viesti += f"• **{s['nimi']}** ({tyyppi}) -> <@{s['discord_id']}>\n"
    await ctx.send(viesti)

# ==========================================
# 5. TARKISTUSLOOPPI (STREAMS TAB + COOKIES)
# ==========================================

@tasks.loop(seconds=60)
async def tarkistuskierros():
    # Käytetään evästeitä, jotta YouTube ei luule meitä botiksi ja estä pääsyä
    cookies = {'CONSENT': 'YES+cb.20210328-17-p0.en+FX+419'}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }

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

                    # --- YOUTUBE LOGIIKKA (STREAMS TAB SCRAPE) ---
                    if s.get("tyyppi") == "youtube":
                        # Tarkistetaan /streams välilehti (toimii 24/7 radioille paremmin)
                        url = f"https://www.youtube.com/channel/{s['yt_id']}/streams"
                        async with session.get(url, headers=headers, cookies=cookies) as res:
                            html = await res.text()
                            
                            # Etsitään LIVE badgea HTML-koodista
                            if '"style":"BADGE_STYLE_TYPE_LIVE"' in html or '"text":"LIVE"' in html:
                                on_live = True
                                
                                # Jos tila muuttuu liveksi, yritetään hakea tarkempi tieto
                                if not oli_live:
                                    # Linkki on turvallisinta laittaa vain kanavan live-urliin
                                    live_data = {
                                        "title": f"🔴 {s['nimi']} on LIVESSÄ!",
                                        "url": f"https://www.youtube.com/channel/{s['yt_id']}/live",
                                        "thumb": f"https://i.ytimg.com/vi/Dummy/hqdefault.jpg" # Oletuskuva
                                    }
                                    
                                    # Yritetään hakea oikea thumb API:lla (jos API sattuu vastaamaan)
                                    try:
                                        api_url = f"https://www.googleapis.com/youtube/v3/channels?part=snippet&id={s['yt_id']}&key={YT_API_KEY}"
                                        async with session.get(api_url) as a_res:
                                            a_data = await a_res.json()
                                            if a_data.get('items'):
                                                live_data["thumb"] = a_data['items'][0]['snippet']['thumbnails']['high']['url']
                                    except: pass

                    # --- TWITCH LOGIIKKA ---
                    elif s.get("tyyppi") == "twitch":
                        token = await hae_uusi_twitch_token(session)
                        if token:
                            t_headers = {"Client-ID": TWITCH_CLIENT_ID, "Authorization": f"Bearer {token}"}
                            url = f"https://api.twitch.tv/helix/streams?user_login={s['nimi']}"
                            async with session.get(url, headers=t_headers) as res:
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

                    member = guild.get_member(s["discord_id"])
                    
                    if on_live and not oli_live:
                        if live_data:
                            kanava = bot.get_channel(s["kanava_id"])
                            if kanava:
                                embed = discord.Embed(title=live_data["title"], url=live_data["url"], color=0x9b59b6)
                                embed.set_author(name=f"{s['nimi']} aloitti striimin!")
                                embed.set_image(url=live_data["thumb"])
                                await kanava.send(content=f"🔴 **{s['nimi']}** on livenä! {member.mention if member else ''}", embed=embed)
                        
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
                    print(f"⚠️ Virhe: {e}")

@bot.event
async def on_ready():
    print(f"✅ Botti kirjautui sisään: {bot.user}")
    seurattavat_maara = 0
    async for doc in asetukset_col.find({}): seurattavat_maara += len(doc.get("seurattavat", []))
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name=f"{seurattavat_maara} striimiä"))
    if not tarkistuskierros.is_running(): tarkistuskierros.start()

keep_alive()
bot.run(DISCORD_BOT_TOKEN)
