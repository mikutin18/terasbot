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
mongo_url = os.getenv("MONGO_URL")
if not mongo_url:
    print("❌ VIRHE: MONGO_URL puuttuu!")
db = AsyncIOMotorClient(mongo_url)["twitch_botti_db"]
asetukset_col, tilat_col = db["asetukset"], db["tilat"]

bot.twitch_state = {"token": None, "vanhenee": None}
bot.ensimmainen_kierros = True 
KICK_HEADERS = {"User-Agent": "Mozilla/5.0"}

# --- KEEP-ALIVE PALVELIN (Render yhteensopiva) ---
app = Flask('')

@app.route('/')
def home():
    return "Botti on hengissä!", 200

def run_flask():
    # Render vaatii PORT-ympäristömuuttujan lukemista
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

# ==========================================
# 2. APUFUNKTIOT
# ==========================================
async def hae_uusi_twitch_token(session):
    nyky = datetime.datetime.now()
    if bot.twitch_state["token"] and nyky < bot.twitch_state["vanhenee"]:
        return bot.twitch_state["token"]
    url = "https://id.twitch.tv/oauth2/token"
    params = {
        "client_id": os.getenv("TWITCH_ID"), 
        "client_secret": os.getenv("TWITCH_SECRET"), 
        "grant_type": "client_credentials"
    }
    async with session.post(url, data=params) as res:
        if res.status == 200:
            data = await res.json()
            bot.twitch_state.update({
                "token": data["access_token"], 
                "vanhenee": nyky + datetime.timedelta(seconds=data["expires_in"] - 60)
            })
            return data["access_token"]
    return None

# ==========================================
# 3. TERVETULOVIES-OMINAISUUS
# ==========================================
@bot.event
async def on_member_join(member):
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
    if not ctx.author.guild_permissions.administrator: return
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"rooli_id": role.id}}, upsert=True)
    await ctx.send(f"✅ Tämän palvelimen ilmoitusrooliksi asetettu: **{role.name}**")

@bot.command()
async def poista_rooli(ctx):
    if not ctx.author.guild_permissions.administrator: return
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$unset": {"rooli_id": ""}})
    await ctx.send("✅ **Lives-rooli poistettu.**")

@bot.command()
async def ohje(ctx):
    embed = discord.Embed(title="🤖 Teräsbot - Ohjeet", color=0x9b59b6)
    embed.add_field(name="⚙️ Admin", value="`!aseta_rooli @rooli`\n`!poista_rooli`", inline=False)
    embed.add_field(name="➕ Lisää", value="`!twitch_lisaa [nimi]`\n`!kick_lisaa [nimi]`\n`!yt_lisaa [nimi]`", inline=False)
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
                    oli_live = (tdoc or {}).get("live", False)
                    on_live, ldata = False, {}

                    # --- Twitch Tarkistus ---
                    if s["tyyppi"] == "twitch":
                        tk = await hae_uusi_twitch_token(session)
                        if tk:
                            async with session.get(f"https://api.twitch.tv/helix/streams?user_login={s['nimi']}", 
                                                   headers={"Client-ID": os.getenv("TWITCH_ID"), "Authorization": f"Bearer {tk}"}) as r:
                                d = await r.json()
                                if d.get("data"):
                                    st = d["data"][0]
                                    on_live, ldata = True, {"t": st["title"], "u": f"https://twitch.tv/{s['nimi']}", "i": st["thumbnail_url"].replace("{width}", "1280").replace("{height}", "720")}

                    # (Muut tyypit YouTube/Kick tässä samalla logiikalla...)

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
    await bot.change_presence(status=discord.Status.online, activity=discord.Activity(type=discord.ActivityType.playing, name="!ohje"))
    print(f"✅ Botti päällä: {bot.user}")
    if not tarkistuskierros.is_running(): 
        tarkistuskierros.start()

# ==========================================
# KÄYNNISTYS
# ==========================================
if __name__ == "__main__":
    # 1. Käynnistä Flask taustalle
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()
    
    # 2. Käynnistä Discord-botti
    token = os.getenv("DISCORD_TOKEN") or os.getenv("DISCORD_BOT_TOKEN")
    if token:
        bot.run(token)
    else:
        print("❌ DISCORD_TOKEN puuttuu!")
