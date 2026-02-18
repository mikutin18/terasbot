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

ROLE_ID = 123456789012345678 # Muista päivittää oikeaksi

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

mongo_client = AsyncIOMotorClient(MONGO_CONNECTION_STRING)
db = mongo_client["twitch_botti_db"]
asetukset_col = db["asetukset"]
tilat_col = db["tilat"]

bot.twitch_state = {"token": None, "vanhenee": None}
bot.ensimmainen_kierros = True 

KICK_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
}

# ==========================================
# 2. SERVERI (KEEP-ALIVE)
# ==========================================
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
    embed.add_field(name="🟢 !kick_lisaa [nimi]", value="Lisää Kick-kanava.", inline=False)
    embed.add_field(name="📥 !massatuonti @Rooli", value="Lisää kaikki roolin jäsenet Twitch-seurantaan.", inline=False)
    embed.add_field(name="🗑️ !yt_poista [nimi]", value="Poista kanava listalta.", inline=False)
    embed.add_field(name="📋 !yt_lista", value="Listaa seurattavat kanavat.", inline=False)
    await ctx.send(embed=embed)

@bot.command(name="massatuonti")
async def massatuonti(ctx, role: discord.Role):
    if not ctx.author.guild_permissions.administrator: 
        return await ctx.send("❌ Vain ylläpitäjät.")
    
    await ctx.send(f"⏳ Tuodaan jäseniä roolista `{role.name}`... (Oletus: Twitch)")
    lisatty = 0
    for member in role.members:
        # Käytetään Discord-nimeä Twitch-nimenä
        nimi = member.name.lower()
        uusi = {"nimi": nimi, "discord_id": member.id, "kanava_id": ctx.channel.id, "tyyppi": "twitch"}
        await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi}}, upsert=True)
        lisatty += 1
    
    await ctx.send(f"✅ Massatuonti valmis! Lisätty `{lisatty}` striimaajaa.")

@bot.command(name="kick_lisaa")
async def kick_lisaa(ctx, nimi: str, kayt: discord.Member = None):
    if not ctx.author.guild_permissions.administrator: return
    if kayt is None: kayt = ctx.author
    uusi = {"nimi": nimi, "discord_id": kayt.id, "kanava_id": ctx.channel.id, "tyyppi": "kick"}
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi}}, upsert=True)
    await tilat_col.delete_one({"_id": f"{ctx.guild.id}_{nimi}"})
    await ctx.send(f"✅ Kick-kanava **{nimi}** lisätty seurantaan!")

@bot.command(name="yt_lisaa")
async def yt_lisaa(ctx, kanava_nimi: str, kayttaja: discord.Member = None):
    if not ctx.author.guild_permissions.administrator: return await ctx.send("❌ Vain ylläpitäjät.")
    if kayttaja is None: kayttaja = ctx.author
    async with aiohttp.ClientSession() as session:
        puhdas = kanava_nimi.replace("@", "")
        if puhdas.startswith("UC") and len(puhdas) > 10:
            url = f"https://www.googleapis.com/youtube/v3/channels?part=snippet&id={puhdas}&key={YT_API_KEY}"
        else:
            url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&q={puhdas}&type=channel&key={YT_API_KEY}"
        async with session.get(url) as res:
            data = await res.json()
            if not data.get('items'): return await ctx.send("❌ Ei löytynyt.")
            item = data['items'][0]
            yt_id = item['id']['channelId'] if 'channelId' in item['id'] else item['id']
            oikea_nimi = item['snippet']['title']
    uusi = {"nimi": oikea_nimi, "yt_id": yt_id, "discord_id": kayttaja.id, "kanava_id": ctx.channel.id, "tyyppi": "youtube"}
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi}}, upsert=True)
    await ctx.send(f"✅ **{oikea_nimi}** (YT) lisätty!")

@bot.command(name="twitch_lisaa")
async def twitch_lisaa(ctx, nimi: str, kayt: discord.Member = None):
    if not ctx.author.guild_permissions.administrator: return
    if kayt is None: kayt = ctx.author
    uusi = {"nimi": nimi, "discord_id": kayt.id, "kanava_id": ctx.channel.id, "tyyppi": "twitch"}
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi}}, upsert=True)
    await ctx.send(f"✅ Twitch **{nimi}** lisätty!")

@bot.command(name="yt_poista")
async def yt_poista(ctx, *, haku: str):
    if not ctx.author.guild_permissions.administrator: return
    server_doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if not server_doc: return
    uudet = [s for s in server_doc.get("seurattavat", []) if haku.lower() not in s["nimi"].lower()]
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"seurattavat": uudet}})
    await ctx.send(f"🗑️ **{haku}** poistettu seurannasta.")

@bot.command(name="yt_lista")
async def yt_lista(ctx):
    doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if not doc or not doc.get("seurattavat"): return await ctx.send("📭 Lista on tyhjä.")
    txt = "**Seurattavat kanavat:**\n"
    for s in doc["seurattavat"]:
        t = s.get("tyyppi", "YT").upper()
        txt += f"• **{s['nimi']}** ({t}) -> <@{s['discord_id']}>\n"
    await ctx.send(txt)

# ==========================================
# 5. TARKISTUSLOOPPI
# ==========================================
@tasks.loop(seconds=60)
async def tarkistuskierros():
    yt_cookies = {'CONSENT': 'YES+cb.20210328-17-p0.en+FX+419'}
    yt_headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"}
    
    async with aiohttp.ClientSession() as session:
        cursor = asetukset_col.find({})
        kaikki_serverit = await cursor.to_list(length=None)
        
        for server in kaikki_serverit:
            guild = bot.get_guild(server["_id"])
            if not guild: continue
            role = guild.get_role(ROLE_ID)
            
            for s in server.get("seurattavat", []):
                try:
                    tunniste = s.get('yt_id', s['nimi'])
                    tid = f"{guild.id}_{tunniste}"
                    
                    tdoc = await tilat_col.find_one({"_id": tid})
                    oli_live = tdoc["live"] if tdoc else False
                    on_live = False
                    ldata = {}

                    # --- ALUSTAKOHTAISET TARKISTUKSET ---
                    if s.get("tyyppi") == "youtube":
                        api_url = f"https://www.googleapis.com/youtube/v3/channels?part=snippet&id={s['yt_id']}&key={YT_API_KEY}"
                        async with session.get(api_url) as res:
                            data = await res.json()
                            if data.get('items') and data['items'][0]['snippet'].get('liveBroadcastContent') == 'live':
                                on_live = True
                                ldata = {"title": f"🔴 {s['nimi']} on LIVESSÄ!", "url": f"https://www.youtube.com/channel/{s['yt_id']}/live", "thumb": data['items'][0]['snippet']['thumbnails']['high']['url']}
                        
                        if not on_live and not oli_live:
                            surl = f"https://www.youtube.com/channel/{s['yt_id']}/streams"
                            async with session.get(surl, headers=yt_headers, cookies=yt_cookies) as hres:
                                html = await hres.text()
                                if '"style":"BADGE_STYLE_TYPE_LIVE"' in html or '"text":"LIVE"' in html:
                                    on_live = True
                                    ldata = {"title": f"🔴 {s['nimi']} on LIVESSÄ!", "url": f"https://www.youtube.com/channel/{s['yt_id']}/live", "thumb": "https://i.ytimg.com/vi/Dummy/hqdefault.jpg"}

                    elif s.get("tyyppi") == "twitch":
                        token = await hae_uusi_twitch_token(session)
                        if token:
                            headers_t = {"Client-ID": TWITCH_CLIENT_ID, "Authorization": f"Bearer {token}"}
                            turl = f"https://api.twitch.tv/helix/streams?user_login={s['nimi']}"
                            async with session.get(turl, headers=headers_t) as res:
                                if res.status == 200:
                                    d = await res.json()
                                    if d.get("data"):
                                        on_live = True
                                        st = d["data"][0]
                                        ldata = {"title": st["title"], "url": f"https://www.twitch.tv/{s['nimi']}", "thumb": st["thumbnail_url"].replace("{width}", "1280").replace("{height}", "720")}

                    elif s.get("tyyppi") == "kick":
                        kurl = f"https://kick.com/api/v1/channels/{s['nimi']}"
                        async with session.get(kurl, headers=KICK_HEADERS) as res:
                            if res.status == 200:
                                kdata = await res.json()
                                if kdata.get("livestream"):
                                    on_live = True
                                    ls = kdata["livestream"]
                                    ldata = {"title": ls.get("session_title", "Kick Live!"), "url": f"https://kick.com/{s['nimi']}", "thumb": ls.get("thumbnail", {}).get("url", "")}

                    # --- ILMOITUKSEN HALLINTA ---
                    member = guild.get_member(s["discord_id"])
                    
                    if on_live and not oli_live:
                        if ldata and not bot.ensimmainen_kierros:
                            kanava = bot.get_channel(s["kanava_id"])
                            if kanava:
                                embed = discord.Embed(title=ldata["title"], url=ldata["url"], color=0x53fc18 if s.get("tyyppi") == "kick" else 0x9b59b6)
                                if ldata.get("thumb"): embed.set_image(url=ldata["thumb"])
                                viesti = await kanava.send(content=f"🔴 **{s['nimi']}** on livenä! {member.mention if member else ''}", embed=embed)
                                await tilat_col.update_one({"_id": tid}, {"$set": {"live": True, "viesti_id": viesti.id}}, upsert=True)
                        else:
                            await tilat_col.update_one({"_id": tid}, {"$set": {"live": True}}, upsert=True)
                        
                        if member and role:
                            try: await member.add_roles(role)
                            except: pass
                            
                    elif not on_live and oli_live:
                        # POISTETAAN VIESTI KUN STRIIMI LOPPUU
                        if tdoc and "viesti_id" in tdoc:
                            kanava = bot.get_channel(s["kanava_id"])
                            if kanava:
                                try:
                                    v_id = tdoc["viesti_id"]
                                    vanha_viesti = await kanava.fetch_message(v_id)
                                    await vanha_viesti.delete()
                                    print(f"🗑️ Poistettu ilmoitus: {s['nimi']}")
                                except: pass

                        await tilat_col.update_one({"_id": tid}, {"$set": {"live": False}, "$unset": {"viesti_id": ""}}, upsert=True)
                        if member and role:
                            try: await member.remove_roles(role)
                            except: pass

                except Exception as e:
                    print(f"⚠️ Virhe ({s['nimi']}): {e}")

        bot.ensimmainen_kierros = False

# ==========================================
# 6. KÄYNNISTYS
# ==========================================
@bot.event
async def on_ready():
    if not hasattr(bot, 'kaynnistetty'):
        print(f"✅ Botti kirjautui sisään: {bot.user}")
        if not tarkistuskierros.is_running(): 
            tarkistuskierros.start()
        bot.kaynnistetty = True

keep_alive()
bot.run(DISCORD_BOT_TOKEN)
