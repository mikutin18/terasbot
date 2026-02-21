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

# ADMIN-KANAVAN ID LOKITUKSIA VARTEN
ADMIN_LOGI_ID = int(os.getenv("ADMIN_LOGI_ID", 0))

# TÄRKEÄÄ: Kaikki intentsit päälle
intents = discord.Intents.default()
intents.message_content = True  
intents.members = True 
intents.presences = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Tietokantayhteys
mongo_url = os.getenv("MONGO_URL")
db = AsyncIOMotorClient(mongo_url)["twitch_botti_db"]
asetukset_col, tilat_col = db["asetukset"], db["tilat"]

bot.twitch_state = {"token": None, "vanhenee": None}

# --- KEEP-ALIVE (Render) ---
app = Flask('')
@app.route('/')
def home(): return "Botti on hengissä!", 200

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

# ==========================================
# 2. LOKITUSFUNKTIO
# ==========================================
async def loki(viesti, tyyppi="info"):
    aika = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[{aika}] [{tyyppi.upper()}] {viesti}")
    
    if ADMIN_LOGI_ID != 0:
        try:
            admin_kanava = bot.get_channel(ADMIN_LOGI_ID) or await bot.fetch_channel(ADMIN_LOGI_ID)
            if admin_kanava:
                vari = 0x9b59b6 if tyyppi == "info" else 0xe74c3c
                embed = discord.Embed(description=f"**{tyyppi.upper()}:** {viesti}", color=vari)
                await admin_kanava.send(embed=embed)
        except Exception as e:
            print(f"[{aika}] [ERROR] Lokiviestin lähetys Discordiin epäonnistui: {e}")

# ==========================================
# 3. KOMENNOT
# ==========================================
@bot.command(name="ohje")
async def ohje(ctx):
    embed = discord.Embed(
        title="🤖 Teräsbot - Ohjeet", 
        description="Tässä on listaus botin komennoista.",
        color=0x9b59b6
    )
    embed.add_field(name="⚙️ Admin", value="`!aseta_rooli @rooli` - Valitse pingattava rooli\n`!poista [nimi]` - Poista seuranta", inline=False)
    embed.add_field(name="➕ Lisää seurattavia", value="`!twitch_lisaa [nimi]`\n`!kick_lisaa [nimi]`\n`!yt_lisaa [nimi]`", inline=False)
    embed.set_footer(text="Botti tarkistaa striimit minuutin välein.")
    
    try:
        await ctx.send(embed=embed)
    except Exception as e:
        await loki(f"Virhe ohje-viestin lähetyksessä: {e}", "error")

@bot.command()
async def aseta_rooli(ctx, role: discord.Role):
    if isinstance(ctx.channel, discord.DMChannel):
        return await ctx.send("❌ Tätä komentoa voi käyttää vain palvelimella.")
        
    if not ctx.author.guild_permissions.administrator: return
    
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"rooli_id": role.id}}, upsert=True)
    await ctx.send(f"✅ Ilmoitusrooli asetettu: **{role.name}**")

async def lisaa_seuranta(ctx, nimi, tyyppi):
    if isinstance(ctx.channel, discord.DMChannel):
        return await ctx.send("❌ Lisää seurattavat palvelimen kanavalla, jonne haluat ilmoitukset.")
        
    if not ctx.author.guild_permissions.administrator: return
    
    puhdas_nimi = nimi.lower().lstrip('@')
    uusi = {"nimi": puhdas_nimi, "discord_id": ctx.author.id, "kanava_id": ctx.channel.id, "tyyppi": tyyppi}
    
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi}}, upsert=True)
    await ctx.send(f"✅ **{puhdas_nimi}** ({tyyppi}) lisätty seurantaan!")
    await loki(f"Uusi seuranta lisätty: {puhdas_nimi} ({tyyppi})")

@bot.command()
async def twitch_lisaa(ctx, n): await lisaa_seuranta(ctx, n, "twitch")

@bot.command()
async def kick_lisaa(ctx, n): await lisaa_seuranta(ctx, n, "kick")

@bot.command()
async def yt_lisaa(ctx, n): await lisaa_seuranta(ctx, n, "youtube")

@bot.command()
async def poista(ctx, *, haku):
    if isinstance(ctx.channel, discord.DMChannel):
        return await ctx.send("❌ Poista seurannat palvelimen kautta.")
        
    if not ctx.author.guild_permissions.administrator: return
    
    doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if doc:
        uudet = [s for s in doc.get("seurattavat", []) if haku.lower() not in s["nimi"].lower()]
        await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"seurattavat": uudet}})
        await ctx.send(f"🗑️ **{haku}** poistettu listalta.")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    await loki(f"Komento-virhe ({ctx.command}): {error}", "error")

# ==========================================
# 4. API TARKISTUSFUNKTIOT (REFAKTOROITU)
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
            bot.twitch_state.update({
                "token": data["access_token"], 
                "vanhenee": nyky + datetime.timedelta(seconds=data["expires_in"] - 60)
            })
            return data["access_token"]
    return None

async def tarkista_twitch(session, nimi):
    tk = await hae_uusi_twitch_token(session)
    if not tk: return False, {}
    
    headers = {"Client-ID": os.getenv("TWITCH_ID"), "Authorization": f"Bearer {tk}"}
    async with session.get(f"https://api.twitch.tv/helix/streams?user_login={nimi}", headers=headers) as r:
        if r.status == 200:
            d = await r.json()
            if d.get("data"):
                st = d["data"][0]
                return True, {
                    "t": st["title"], 
                    "u": f"https://twitch.tv/{nimi}", 
                    "i": st["thumbnail_url"].replace("{width}", "1280").replace("{height}", "720"),
                    "color": 0x6441a5
                }
    return False, {}

async def tarkista_youtube(session, nimi):
    # TODO: Lisää YouTube API logiikka tänne
    return False, {}

async def tarkista_kick(session, nimi):
    # TODO: Lisää Kick API logiikka tänne
    return False, {}

# ==========================================
# 5. PÄÄLOOPPI
# ==========================================
@tasks.loop(seconds=60)
async def tarkistuskierros():
    async with aiohttp.ClientSession() as session:
        async for server in asetukset_col.find({}):
            guild = bot.get_guild(server["_id"])
            if not guild: continue
            
            # Haetaan palvelimen asettama rooli pingausta varten
            rooli_id = server.get("rooli_id")
            ping_teksti = f"<@&{rooli_id}> " if rooli_id else ""
            
            for s in server.get("seurattavat", []):
                try:
                    # Lisätty s["tyyppi"] ID:hen, jotta samannimiset eri alustoilla eivät mene sekaisin
                    tid = f"{guild.id}_{s['nimi']}_{s['tyyppi']}"
                    tdoc = await tilat_col.find_one({"_id": tid})
                    oli_live = (tdoc or {}).get("live", False)
                    on_live, ldata = False, {}

                    # Kutsuu oikeaa funktiota alustan perusteella
                    if s["tyyppi"] == "twitch":
                        on_live, ldata = await tarkista_twitch(session, s["nimi"])
                    elif s["tyyppi"] == "youtube":
                        on_live, ldata = await tarkista_youtube(session, s["nimi"])
                    elif s["tyyppi"] == "kick":
                        on_live, ldata = await tarkista_kick(session, s["nimi"])

                    # Jos striimi alkoi
                    if on_live and not oli_live:
                        kanava = bot.get_channel(s["kanava_id"]) or await bot.fetch_channel(s["kanava_id"])
                        if kanava:
                            embed = discord.Embed(title=ldata["t"], url=ldata["u"], color=ldata.get("color", 0x9b59b6))
                            if "i" in ldata:
                                embed.set_image(url=ldata["i"])
                                
                            msg = await kanava.send(content=f"{ping_teksti}🔴 **{s['nimi']}** on livenä!", embed=embed)
                            await tilat_col.update_one({"_id": tid}, {"$set": {"live": True, "viesti_id": msg.id}}, upsert=True)

                    # Jos striimi loppui
                    elif not on_live and oli_live:
                        await tilat_col.update_one({"_id": tid}, {"$set": {"live": False}}, upsert=True)

                except Exception as e:
                    await loki(f"Silmukkavirhe seurattavalla {s['nimi']}: {e}", "error")

@bot.event
async def on_ready():
    print(f"✅ Botti on päällä: {bot.user}")
    if not tarkistuskierros.is_running():
        tarkistuskierros.start()

# ==========================================
# 6. KÄYNNISTYS
# ==========================================
if __name__ == "__main__":
    Thread(target=run_flask, daemon=True).start()
    bot.run(os.getenv("DISCORD_TOKEN"))
