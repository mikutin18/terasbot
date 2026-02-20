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

# --- MÄÄRITÄ TÄHÄN ADMIN-KANAVAN ID (LOKITUSTA VARTEN) ---
# Voit asettaa tämän myös .env tiedostoon nimellä ADMIN_LOGI_ID
ADMIN_LOGI_ID = int(os.getenv("1474383808441880732", 0)) 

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
# 2. PARANNETTU LOKITUSJÄRJESTELMÄ
# ==========================================
async def loki(viesti, tyyppi="info", ctx=None):
    """
    Lähettää lokiviestin admin-kanavalle ja tulostaa konsoliin.
    """
    aika = datetime.datetime.now().strftime("%H:%M:%S")
    logi_teksti = f"[{aika}] [{tyyppi.upper()}] {viesti}"
    print(logi_teksti)

    # Värit ja ikonit
    vari = 0x9b59b6 if tyyppi == "info" else 0xe74c3c
    ikoni = "ℹ️" if tyyppi == "info" else "⚠️"

    # Lähetetään admin-kanavalle jos ID on asetettu
    if ADMIN_LOGI_ID != 0:
        try:
            admin_kanava = bot.get_channel(ADMIN_LOGI_ID) or await bot.fetch_channel(ADMIN_LOGI_ID)
            if admin_kanava:
                embed = discord.Embed(description=f"{ikoni} {viesti}", color=vari)
                await admin_kanava.send(embed=embed)
        except Exception as e:
            print(f"Lokitusvirhe: {e}")
    
    # Jos komento on juuri annettu (ctx löytyy), vastataan myös sinne
    if ctx:
        await ctx.send(f"{ikoni} **Loki:** {viesti}", delete_after=10)

# ==========================================
# 3. APUFUNKTIOT JA KOMENNOT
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
            await loki("Twitch API Token päivitetty.", "info")
            return data["access_token"]
        else:
            await loki(f"Twitch Token haku epäonnistui: {res.status}", "error")
    return None

@bot.command()
async def aseta_rooli(ctx, role: discord.Role):
    if not ctx.author.guild_permissions.administrator: return
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"rooli_id": role.id}}, upsert=True)
    await ctx.send(f"✅ Ilmoitusrooli asetettu: **{role.name}**")
    await loki(f"Palvelin {ctx.guild.name}: Rooli päivitetty -> {role.name}", "info")

async def lisaa_seuranta(ctx, nimi, tyyppi):
    if not ctx.author.guild_permissions.administrator: return
    puhdas_nimi = nimi.lower().lstrip('@')
    uusi = {"nimi": puhdas_nimi, "discord_id": ctx.author.id, "kanava_id": ctx.channel.id, "tyyppi": tyyppi}
    
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi}}, upsert=True)
    await ctx.send(f"✅ {tyyppi.capitalize()} **{puhdas_nimi}** lisätty!")
    await loki(f"Lisätty seuranta: {puhdas_nimi} ({tyyppi}) - Lisääjä: {ctx.author}", "info")

@bot.command()
async def twitch_lisaa(ctx, n): await lisaa_seuranta(ctx, n, "twitch")

# ==========================================
# 4. TARKISTUSLOOPPI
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
                    tid = f"{guild.id}_{s['nimi']}"
                    tdoc = await tilat_col.find_one({"_id": tid})
                    oli_live = (tdoc or {}).get("live", False)
                    on_live, ldata = False, {}

                    if s["tyyppi"] == "twitch":
                        tk = await hae_uusi_twitch_token(session)
                        if tk:
                            url = f"https://api.twitch.tv/helix/streams?user_login={s['nimi']}"
                            headers = {"Client-ID": os.getenv("TWITCH_ID"), "Authorization": f"Bearer {tk}"}
                            async with session.get(url, headers=headers) as r:
                                if r.status == 200:
                                    d = await r.json()
                                    if d.get("data"):
                                        st = d["data"][0]
                                        on_live, ldata = True, {"t": st["title"], "u": f"https://twitch.tv/{s['nimi']}", "i": st["thumbnail_url"].replace("{width}", "1280").replace("{height}", "720")}

                    if on_live and not oli_live:
                        kanava = bot.get_channel(s["kanava_id"]) or await bot.fetch_channel(s["kanava_id"])
                        if kanava:
                            embed = discord.Embed(title=ldata["t"], url=ldata["u"], color=0x6441a5)
                            embed.set_image(url=f"{ldata['i']}?t={datetime.datetime.now().timestamp()}")
                            content = f"🔴 **{s['nimi']}** on livenä! {role.mention if role else ''}"
                            msg = await kanava.send(content=content, embed=embed)
                            await tilat_col.update_one({"_id": tid}, {"$set": {"live": True, "viesti_id": msg.id}}, upsert=True)
                            await loki(f"ILMOITUS LÄHETETTY: {s['nimi']} on livenä.", "info")

                    elif not on_live and oli_live:
                        if tdoc and tdoc.get("viesti_id"):
                            kanava = bot.get_channel(s["kanava_id"]) or await bot.fetch_channel(s["kanava_id"])
                            try:
                                m = await kanava.fetch_message(tdoc["viesti_id"])
                                await m.delete()
                            except: pass
                        await tilat_col.update_one({"_id": tid}, {"$set": {"live": False}, "$unset": {"viesti_id": ""}}, upsert=True)
                        await loki(f"Striimi päättyi: {s['nimi']}", "info")

                except Exception as e:
                    await loki(f"Virhe seurannassa ({s['nimi']}): {e}", "error")

@bot.event
async def on_ready():
    await loki(f"Botti käynnistyi käyttäjänä {bot.user}", "info")
    if not tarkistuskierros.is_running(): tarkistuskierros.start()

if __name__ == "__main__":
    Thread(target=run_flask, daemon=True).start()
    bot.run(os.getenv("DISCORD_TOKEN"))
