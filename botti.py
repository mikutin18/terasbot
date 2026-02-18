import discord
from discord.ext import commands, tasks
import aiohttp, datetime, os, asyncio
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from flask import Flask
from threading import Thread

# ==========================================
# 1. ASETUKSET JA ALUSTUS
# ==========================================
load_dotenv()
ROLE_ID = 1224065105780539472 # Päivitä tämä!

intents = discord.Intents.default()
intents.message_content = intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

db = AsyncIOMotorClient(os.getenv("MONGO_URL"))["twitch_botti_db"]
asetukset_col, tilat_col = db["asetukset"], db["tilat"]

bot.twitch_state = {"token": None, "vanhenee": None}
bot.ensimmainen_kierros = True 
KICK_HEADERS = {"User-Agent": "Mozilla/5.0"}

# Keep-Alive palvelin tiivistettynä
app = Flask('')
@app.route('/')
def home(): return "Botti on hengissä!"
def run(): 
    Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))).start()

# ==========================================
# 2. APUFUNKTIOT
# ==========================================
async def hae_uusi_twitch_token(session):
    nyky = datetime.datetime.now()
    if bot.twitch_state["token"] and nyky < bot.twitch_state["vanhenee"]:
        return bot.twitch_state["token"]
    url = "https://id.twitch.tv/oauth2/token"
    params = {"client_id": os.getenv("TWITCH_ID"), "client_secret": os.getenv("TWITCH_SECRET"), "grant_type": "client_credentials"}
    async with session.post(url, data=params) as res:
        if res.status == 200:
            data = await res.json()
            bot.twitch_state["token"] = data["access_token"]
            bot.twitch_state["vanhenee"] = nyky + datetime.timedelta(seconds=data["expires_in"] - 60)
            return data["access_token"]
    return None

# ==========================================
# 3. KOMENNOT (Yhdistetty logiikka)
# ==========================================
@bot.command()
async def ohje(ctx):
    e = discord.Embed(title="📢 Ohjeet", color=0x9b59b6)
    e.add_field(name="➕ Lisää", value="`!yt_lisaa`, `!twitch_lisaa`, `!kick_lisaa` [nimi]")
    e.add_field(name="📋 Listat", value="`!yt_lista`, `!twitch_lista`, `!kick_lista`")
    e.add_field(name="📥 Muut", value="`!massatuonti @rooli`, `!poista [nimi]`")
    await ctx.send(embed=e)

async def lisaa_seuranta(ctx, nimi, tyyppi, yt_id=None):
    if not ctx.author.guild_permissions.administrator: return
    uusi = {"nimi": nimi.lower(), "discord_id": ctx.author.id, "kanava_id": ctx.channel.id, "tyyppi": tyyppi}
    if yt_id: uusi["yt_id"] = yt_id
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi}}, upsert=True)
    await ctx.send(f"✅ {tyyppi.capitalize()} **{nimi}** lisätty!")

@bot.command()
async def twitch_lisaa(ctx, n): await lisaa_seuranta(ctx, n, "twitch")
@bot.command()
async def kick_lisaa(ctx, n): await lisaa_seuranta(ctx, n, "kick")

@bot.command()
async def yt_lisaa(ctx, nimi):
    url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&q={nimi}&type=channel&key={os.getenv('YT_API_KEY')}"
    async with aiohttp.ClientSession() as s:
        async with s.get(url) as r:
            data = await r.json()
            if data.get('items'):
                item = data['items'][0]
                await lisaa_seuranta(ctx, item['snippet']['title'], "youtube", item['id']['channelId'])
            else: await ctx.send("❌ Ei löytynyt.")

@bot.command()
async def massatuonti(ctx, role: discord.Role):
    if not ctx.author.guild_permissions.administrator: return
    for m in role.members:
        await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": {"nimi": m.name.lower(), "discord_id": m.id, "kanava_id": ctx.channel.id, "tyyppi": "twitch"}}}, upsert=True)
    await ctx.send(f"✅ Tuotu {len(role.members)} jäsentä Twitch-listalle.")

async def nayta_lista(ctx, tyyppi, emoji):
    doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    s_list = [s for s in doc.get("seurattavat", []) if s.get("tyyppi") == tyyppi] if doc else []
    txt = f"{emoji} **{tyyppi.upper()} -seuranta:**\n" + "\n".join([f"• {s['nimi']}" for s in s_list])
    await ctx.send(txt if s_list else f"📭 {tyyppi.capitalize()}-lista on tyhjä.")

@bot.command()
async def twitch_lista(ctx): await nayta_lista(ctx, "twitch", "👾")
@bot.command()
async def kick_lista(ctx): await nayta_lista(ctx, "kick", "🟢")
@bot.command()
async def yt_lista(ctx): await nayta_lista(ctx, "youtube", "🔴")

@bot.command()
async def poista(ctx, *, haku):
    if not ctx.author.guild_permissions.administrator: return
    doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if doc:
        uudet = [s for s in doc["seurattavat"] if haku.lower() not in s["nimi"].lower()]
        await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"seurattavat": uudet}})
        await ctx.send(f"🗑️ **{haku}** poistettu.")

# ==========================================
# 4. TARKISTUSLOOPPI (Yksinkertaistettu logiikka)
# ==========================================
@tasks.loop(seconds=60)
async def tarkistuskierros():
    async with aiohttp.ClientSession() as session:
        async for server in asetukset_col.find({}):
            guild = bot.get_guild(server["_id"])
            if not guild: continue
            role = guild.get_role(ROLE_ID)

            for s in server.get("seurattavat", []):
                try:
                    tid = f"{guild.id}_{s.get('yt_id', s['nimi'])}"
                    tdoc = await tilat_col.find_one({"_id": tid})
                    oli_live, on_live, ldata = (tdoc or {}).get("live", False), False, {}

                    # Tarkistuslogiikat (tiivistettynä)
                    if s["tyyppi"] == "youtube":
                        url = f"https://www.googleapis.com/youtube/v3/channels?part=snippet&id={s['yt_id']}&key={os.getenv('YT_API_KEY')}"
                        async with session.get(url) as r:
                            d = await r.json()
                            if d.get('items') and d['items'][0]['snippet'].get('liveBroadcastContent') == 'live':
                                on_live, ldata = True, {"t": s['nimi'], "u": f"https://youtube.com/channel/{s['yt_id']}/live", "i": d['items'][0]['snippet']['thumbnails']['high']['url']}
                    
                    elif s["tyyppi"] == "twitch":
                        token = await hae_uusi_twitch_token(session)
                        if token:
                            async with session.get(f"https://api.twitch.tv/helix/streams?user_login={s['nimi']}", headers={"Client-ID": os.getenv("TWITCH_ID"), "Authorization": f"Bearer {token}"}) as r:
                                d = await r.json()
                                if d.get("data"):
                                    st = d["data"][0]
                                    on_live, ldata = True, {"t": st["title"], "u": f"https://twitch.tv/{s['nimi']}", "i": st["thumbnail_url"].replace("{width}", "1280").replace("{height}", "720")}

                    elif s["tyyppi"] == "kick":
                        async with session.get(f"https://kick.com/api/v1/channels/{s['nimi']}", headers=KICK_HEADERS) as r:
                            if r.status == 200:
                                k = await r.json()
                                if k.get("livestream"):
                                    on_live, ldata = True, {"t": k["livestream"]["session_title"], "u": f"https://kick.com/{s['nimi']}", "i": k["livestream"]["thumbnail"]["url"]}

                    # Tilan päivitys ja ilmoitukset
                    member = guild.get_member(s["discord_id"])
                    if on_live and not oli_live:
                        v_id = None
                        if ldata and not bot.ensimmainen_kierros:
                            kanava = bot.get_channel(s["kanava_id"])
                            if kanava:
                                embed = discord.Embed(title=ldata["t"], url=ldata["u"], color=0x53fc18 if s["tyyppi"]=="kick" else 0x9b59b6)
                                embed.set_image(url=ldata["i"])
                                msg = await kanava.send(content=f"🔴 **{s['nimi']}** on livenä!", embed=embed)
                                v_id = msg.id
                        await tilat_col.update_one({"_id": tid}, {"$set": {"live": True, "viesti_id": v_id}}, upsert=True)
                        if member and role: await member.add_roles(role)
                            
                    elif not on_live and oli_live:
                        if tdoc and tdoc.get("viesti_id"):
                            kanava = bot.get_channel(s["kanava_id"])
                            try:
                                m = await kanava.fetch_message(tdoc["viesti_id"])
                                await m.delete()
                            except: pass
                        await tilat_col.update_one({"_id": tid}, {"$set": {"live": False}, "$unset": {"viesti_id": ""}}, upsert=True)
                        if member and role: await member.remove_roles(role)

                except Exception as e: print(f"⚠️ Virhe ({s['nimi']}): {e}")
        bot.ensimmainen_kierros = False

@bot.event
async def on_ready():
    print(f"✅ Botti: {bot.user}")
    if not tarkistuskierros.is_running(): tarkistuskierros.start()

run()
bot.run(os.getenv("DISCORD_TOKEN"))
