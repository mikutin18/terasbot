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

intents = discord.Intents.default()
intents.message_content = intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Tietokantayhteys
db = AsyncIOMotorClient(os.getenv("MONGO_URL"))["twitch_botti_db"]
asetukset_col, tilat_col = db["asetukset"], db["tilat"]

bot.twitch_state = {"token": None, "vanhenee": None}
bot.ensimmainen_kierros = True 
KICK_HEADERS = {"User-Agent": "Mozilla/5.0"}

# Keep-Alive palvelin Renderiä varten
app = Flask('')
@app.route('/')
def home(): return "Botti on hengissä!"
def run(): Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))).start()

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
            bot.twitch_state.update({"token": data["access_token"], "vanhenee": nyky + datetime.timedelta(seconds=data["expires_in"] - 60)})
            return data["access_token"]
    return None

# ==========================================
# 3. TERVETULOVIES-OMINAISUUS
# ==========================================
@bot.event
async def on_member_join(member):
    # ETSITÄÄN KANAVA (Vaihda name="tervetuloa" jos kanavasi nimi on muu)
    channel = discord.utils.get(member.guild.text_channels, name="tervetuloa")
    
    if channel:
        embed = discord.Embed(
            title=f"Welcome to {member.guild.name}!",
            description=f"Hey {member.mention}, we're glad you're here!",
            color=0x9b59b6
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"Member #{len(member.guild.members)}")
        
        await channel.send(content=member.mention, embed=embed)

# ==========================================
# 4. KOMENNOT
# ==========================================
@bot.command()
async def aseta_rooli(ctx, role: discord.Role):
    """Asettaa palvelinkohtaisen 'Livessä'-roolin."""
    if not ctx.author.guild_permissions.administrator: return
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"rooli_id": role.id}}, upsert=True)
    await ctx.send(f"✅ Tämän palvelimen ilmoitusrooliksi asetettu: **{role.name}**")

@bot.command()
async def poista_rooli(ctx):
    """Poistaa palvelinkohtaisen roolin käytöstä."""
    if not ctx.author.guild_permissions.administrator: return
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$unset": {"rooli_id": ""}})
    await ctx.send("✅ **Lives-rooli poistettu.** Botti ei enää pingaa roolia ilmoituksissa.")

@bot.command()
async def ohje(ctx):
    """Luo kattavan ohje-viestin ylläpitäjille."""
    embed = discord.Embed(
        title="🤖 Teräsbot - Käyttöohjeet",
        description="Tässä on kootusti kaikki komennot ja vinkit botin käyttöön.",
        color=0x9b59b6
    )

    # ASETUKSET
    embed.add_field(
        name="⚙️ Asetukset (Admin)",
        value="`!aseta_rooli @rooli` - Valitse rooli, joka annetaan liven ajaksi.\n"
              "`!poista_rooli` - Poista roolin pingaus ja jako.\n"
              "👉 *Luo kanava* **#tervetuloa** *automaattisia tervehdysviestejä varten.*",
        inline=False
    )

    # SEURANNAN LISÄÄMINEN
    embed.add_field(
        name="➕ Seurannan lisääminen",
        value="`!twitch_lisaa [nimi]`\n"
              "`!kick_lisaa [nimi]`\n"
              "`!yt_lisaa [nimi tai ID]`\n"
              "`!massatuonti @rooli` - Tuo roolin jäsenet Twitch-seurantaan.",
        inline=False
    )

    # YOUTUBE ID OHJE
    embed.add_field(
        name="🔍 YouTube-ID:n löytäminen",
        value="Jos haku nimen perusteella epäonnistuu, käytä kanavan ID-tunnusta:\n"
              "1. Avaa kanava selaimessa.\n"
              "2. Kopioi osoitepalkista **UC**-alkuinen merkkijono.\n"
              "*(Esim: `youtube.com/channel/UCxxxx...`)*\n"
              "3. Käytä sitä: `!yt_lisaa UCxxxx...`",
        inline=False
    )

    # LISTA JA POISTO
    embed.add_field(
        name="📋 Listat ja hallinta",
        value="`!twitch_lista`, `!kick_lista`, `!yt_lista` - Näytä seurattavat.\n"
              "`!poista [nimi]` - Lopeta kanavan seuranta.",
        inline=False
    )

    embed.set_footer(text="Vinkki: Botti poistaa ilmoitukset automaattisesti striimin päätyttyä!")
    await ctx.send(embed=embed)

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
async def yt_lisaa(ctx, n):
    url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&q={n}&type=channel&key={os.getenv('YT_API_KEY')}"
    async with aiohttp.ClientSession() as s:
        async with s.get(url) as r:
            d = await r.json()
            if d.get('items'):
                it = d['items'][0]
                await lisaa_seuranta(ctx, it['snippet']['title'], "youtube", it['id']['channelId'])

@bot.command()
async def massatuonti(ctx, role: discord.Role):
    if not ctx.author.guild_permissions.administrator: return
    for m in role.members:
        await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": {"nimi": m.name.lower(), "discord_id": m.id, "kanava_id": ctx.channel.id, "tyyppi": "twitch"}}}, upsert=True)
    await ctx.send(f"✅ Tuotu {len(role.members)} jäsentä.")

async def nayta_lista(ctx, tyyppi, emoji):
    doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    s_list = [s for s in doc.get("seurattavat", []) if s.get("tyyppi") == tyyppi] if doc else []
    txt = f"{emoji} **{tyyppi.upper()} -seuranta:**\n" + "\n".join([f"• {s['nimi']}" for s in s_list])
    await ctx.send(txt if s_list else "📭 Lista on tyhjä.")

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
# 5. TARKISTUSLOOPPI
# ==========================================
@tasks.loop(seconds=60)
async def tarkistuskierros():
    async with aiohttp.ClientSession() as session:
        async for server in asetukset_col.find({}):
            guild = bot.get_guild(server["_id"])
            if not guild: continue
            
            role_id = server.get("rooli_id")
            role = guild.get_role(role_id) if role_id else None

            for s in server.get("seurattavat", []):
                try:
                    tid = f"{guild.id}_{s.get('yt_id', s['nimi'])}"
                    tdoc = await tilat_col.find_one({"_id": tid})
                    oli_live, on_live, ldata = (tdoc or {}).get("live", False), False, {}

                    # --- Tarkistukset ---
                    if s["tyyppi"] == "youtube":
                        async with session.get(f"https://www.googleapis.com/youtube/v3/channels?part=snippet&id={s['yt_id']}&key={os.getenv('YT_API_KEY')}") as r:
                            d = await r.json()
                            if d.get('items') and d['items'][0]['snippet'].get('liveBroadcastContent') == 'live':
                                on_live, ldata = True, {"t": s['nimi'], "u": f"https://youtube.com/channel/{s['yt_id']}/live", "i": d['items'][0]['snippet']['thumbnails']['high']['url']}
                    
                    elif s["tyyppi"] == "twitch":
                        tk = await hae_uusi_twitch_token(session)
                        if tk:
                            async with session.get(f"https://api.twitch.tv/helix/streams?user_login={s['nimi']}", headers={"Client-ID": os.getenv("TWITCH_ID"), "Authorization": f"Bearer {tk}"}) as r:
                                d = await r.json()
                                if d.get("data"):
                                    st = d["data"][0]
                                    on_live, ldata = True, {"t": st["title"], "u": f"https://twitch.tv/{s['nimi']}", "i": st["thumbnail_url"].replace("{width}", "1280").replace("{height}", "720")}

                    elif s["tyyppi"] == "kick":
                        async with session.get(f"https://kick.com/api/v1/channels/{s['nimi']}", headers={"User-Agent": "Mozilla/5.0"}) as r:
                            if r.status == 200:
                                k = await r.json()
                                if k.get("livestream"):
                                    on_live, ldata = True, {"t": k["livestream"]["session_title"], "u": f"https://kick.com/{s['nimi']}", "i": k["livestream"]["thumbnail"]["url"]}

                    member = guild.get_member(s["discord_id"])
                    
                    if on_live and not oli_live:
                        v_id = None
                        if ldata and not bot.ensimmainen_kierros:
                            kanava = bot.get_channel(s["kanava_id"])
                            if kanava:
                                embed = discord.Embed(title=ldata["t"], url=ldata["u"], color=0x9b59b6).set_image(url=ldata["i"])
                                content = f"🔴 **{s['nimi']}** on livenä!"
                                if role: content += f" {role.mention}"
                                msg = await kanava.send(content=content, embed=embed)
                                v_id = msg.id
                        await tilat_col.update_one({"_id": tid}, {"$set": {"live": True, "viesti_id": v_id}}, upsert=True)
                        if member and role: 
                            try: await member.add_roles(role)
                            except: pass
                            
                    elif not on_live and oli_live:
                        if tdoc and tdoc.get("viesti_id"):
                            kanava = bot.get_channel(s["kanava_id"])
                            try:
                                m = await kanava.fetch_message(tdoc["viesti_id"])
                                await m.delete()
                            except: pass
                        await tilat_col.update_one({"_id": tid}, {"$set": {"live": False}, "$unset": {"viesti_id": ""}}, upsert=True)
                        if member and role: 
                            try: await member.remove_roles(role)
                            except: pass

                except Exception as e: print(f"⚠️ Virhe: {e}")
        bot.ensimmainen_kierros = False

@bot.event
async def on_ready():
    await bot.change_presence(status=discord.Status.online, activity=discord.Activity(type=discord.ActivityType.watching, name="striimejä"))
    print(f"✅ Botti: {bot.user}")
    if not tarkistuskierros.is_running(): tarkistuskierros.start()

run()
bot.run(os.getenv("DISCORD_TOKEN") or os.getenv("DISCORD_BOT_TOKEN"))
