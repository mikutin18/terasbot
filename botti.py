´import discord
from discord.ext import commands, tasks
import aiohttp
import datetime
import os
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from flask import Flask
from threading import Thread

# --- KEEP-ALIVE PALVELIN RENDERIÄ VARTEN ---
app = Flask('')

@app.route('/')
def home():
    return "Botti on hengissä!"

def run_flask():
    # Render käyttää oletuksena porttia 10000
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True # Varmistaa että säie sulkeutuu kun pääprosessi sulkeutuu
    t.start()

# --- ALUSTUS ---
load_dotenv()

TWITCH_CLIENT_ID = os.getenv("TWITCH_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_SECRET")
DISCORD_BOT_TOKEN = os.getenv("DISCORD_TOKEN")
MONGO_CONNECTION_STRING = os.getenv("MONGO_URL")

intents = discord.Intents.default()
intents.message_content = True
# Lisätty presence ja members, jotta botti näkyy varmemmin online-tilassa
intents.presences = True 
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

# Tietokantayhteys
mongo_client = AsyncIOMotorClient(MONGO_CONNECTION_STRING)
db = mongo_client["twitch_botti_db"]
asetukset_col = db["asetukset"]
tilat_col = db["tilat"]

bot.twitch_state = {
    "token": None,
    "vanhenee": None
}
bot.ensimmainen_kierros = True

# --- APUFUNKTIOT ---

async def hae_uusi_twitch_token(session):
    nykyinen_aika = datetime.datetime.now()
    if bot.twitch_state["token"] and bot.twitch_state["vanhenee"]:
        if nykyinen_aika < bot.twitch_state["vanhenee"]:
            return bot.twitch_state["token"]

    url = "https://id.twitch.tv/oauth2/token"
    tiedot = {
        "client_id": TWITCH_CLIENT_ID,
        "client_secret": TWITCH_CLIENT_SECRET,
        "grant_type": "client_credentials"
    }
    
    try:
        async with session.post(url, data=tiedot) as res:
            if res.status == 200:
                data = await res.json()
                bot.twitch_state["token"] = data["access_token"]
                bot.twitch_state["vanhenee"] = nykyinen_aika + datetime.timedelta(seconds=data["expires_in"] - 60)
                print("🔑 Uusi Twitch-token haettu.")
                return bot.twitch_state["token"]
            else:
                print(f"⚠️ Twitch Token virhe: {res.status}")
                return None
    except Exception as e:
        print(f"⚠️ VIRHE tokenin haussa: {e}")
        return None

async def tarkista_striimaaja(session, nimi, token):
    url = "https://api.twitch.tv/helix/streams"
    headers = { "Client-Id": TWITCH_CLIENT_ID, "Authorization": f"Bearer {token}" }
    params = { "user_login": nimi }
    
    try:
        async with session.get(url, headers=headers, params=params) as res:
            if res.status == 200:
                data = await res.json()
                if data.get("data"):
                    s = data["data"][0]
                    return {
                        "live": True,
                        "otsikko": s["title"],
                        "peli": s["game_name"],
                        "kuva": s["thumbnail_url"].replace("{width}x{height}", "1280x720")
                    }
    except Exception as e:
        print(f"⚠️ VIRHE api-kutsussa ({nimi}): {e}")
    return None

# --- TAPAHTUMAT ---

@bot.event
async def on_ready():
    print("--- STATUS ---")
    print(f"✅ Kirjauduttu: {bot.user}")
    print(f"✅ Tietokanta: AsyncIOMotorClient alustettu")
    print("--------------")
    if not tarkistuskierros.is_running():
        tarkistuskierros.start()

# --- KOMENNOT ALKAVAT TÄSTÄ ---

# Apufunktio: Tarkistaa onko käyttäjä Admin
def on_yllapitaja(ctx):
    return ctx.author.guild_permissions.administrator

@bot.command(name="ohje")
async def ohje(ctx):
    embed = discord.Embed(title="Botin komennot", color=0x9146FF)
    embed.add_field(name="!aseta", value="Asettaa nykyisen kanavan ilmoituskanavaksi.", inline=False)
    embed.add_field(name="!lisää <nimi>", value="Lisää Twitch-striimaajan seurantaan.", inline=False)
    embed.add_field(name="!poista <nimi>", value="Poistaa striimaajan seurannasta.", inline=False)
    embed.add_field(name="!lista", value="Näyttää kaikki seuratut striimaajat.", inline=False)
    embed.add_field(name="!nollaa", value="Poistaa kaikki asetukset tältä palvelimelta.", inline=False)
    embed.set_footer(text="Vain ylläpitäjät voivat muokata asetuksia.")
    await ctx.send(embed=embed)

@bot.command(name="aseta")
async def aseta_kanava(ctx):
    if not on_yllapitaja(ctx):
        return await ctx.send("⛔ Sinulla ei ole oikeuksia tähän komentoon.")

    await asetukset_col.update_one(
        {"_id": ctx.guild.id}, 
        {"$set": {"kanava_id": ctx.channel.id}}, 
        upsert=True
    )
    await ctx.send(f"✅ Ilmoitukset lähetetään nyt kanavalle: {ctx.channel.mention}")

@bot.command(name="lisää")
async def lisaa_striimaaja(ctx, nimi: str = None):
    if not on_yllapitaja(ctx):
        return await ctx.send("⛔ Sinulla ei ole oikeuksia tähän komentoon.")
    
    if not nimi:
        return await ctx.send("⚠️ Anna striimaajan nimi. Esim: `!lisää ninja`")

    nimi = nimi.lower() 

    await asetukset_col.update_one(
        {"_id": ctx.guild.id},
        {"$addToSet": {"striimaajat": nimi}},
        upsert=True
    )
    
    # Varmistetaan tila-dokumentti
    await tilat_col.update_one(
        {"_id": nimi},
        {"$setOnInsert": {"tila": "offline"}},
        upsert=True
    )

    await ctx.send(f"✅ Lisätty seurantaan: **{nimi}**")

@bot.command(name="poista")
async def poista_striimaaja(ctx, nimi: str = None):
    if not on_yllapitaja(ctx):
        return await ctx.send("⛔ Sinulla ei ole oikeuksia tähän komentoon.")

    if not nimi:
        return await ctx.send("⚠️ Anna striimaajan nimi. Esim: `!poista ninja`")

    nimi = nimi.lower()

    result = await asetukset_col.update_one(
        {"_id": ctx.guild.id},
        {"$pull": {"striimaajat": nimi}}
    )

    if result.modified_count > 0:
        await ctx.send(f"🗑️ Poistettu seurannasta: **{nimi}**")
    else:
        await ctx.send(f"⚠️ Striimaajaa **{nimi}** ei löytynyt listalta.")

@bot.command(name="lista")
async def listaa_striimaajat(ctx):
    doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    
    if not doc or "striimaajat" not in doc or len(doc["striimaajat"]) == 0:
        return await ctx.send("📭 Tällä palvelimella ei seurata ketään.")

    striimaajat = doc["striimaajat"]
    kanava_id = doc.get("kanava_id")
    kanava_info = f"<#{kanava_id}>" if kanava_id else "Ei asetettu"

    lista_str = ", ".join([f"`{s}`" for s in striimaajat])
    
    embed = discord.Embed(title="Seurattavat striimaajat", description=lista_str, color=0x00FF00)
    embed.add_field(name="Ilmoituskanava", value=kanava_info)
    
    await ctx.send(embed=embed)

@bot.command(name="nollaa")
async def nollaa_tiedot(ctx):
    if not on_yllapitaja(ctx):
        return await ctx.send("⛔ Sinulla ei ole oikeuksia tähän komentoon.")

    await ctx.send("⚠️ Oletko varma? Tämä poistaa kaikki striimaajat ja kanava-asetukset. Vastaa `kyllä` jatkaaksesi.")

    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel and m.content.lower() == "kyllä"

    try:
        await bot.wait_for('message', check=check, timeout=15.0)
    except:
        return await ctx.send("❌ Aika loppui. Nollaus peruttu.")

    await asetukset_col.delete_one({"_id": ctx.guild.id})
    await ctx.send("💥 Kaikki asetukset nollattu tältä palvelimelta.")

# --- TARKISTUSLOOPPI ---

@tasks.loop(seconds=60)
async def tarkistuskierros():
    try:
        async with aiohttp.ClientSession() as session:
            token = await hae_uusi_twitch_token(session)
            if not token: return

            cursor = asetukset_col.find({})
            kaikki_palvelimet = await cursor.to_list(length=None)
            
            uniikit_striimaajat = set()
            server_map = {}

            for doc in kaikki_palvelimet:
                pid = doc["_id"]
                server_map[pid] = doc
                for s in doc.get("striimaajat", []):
                    uniikit_striimaajat.add(s)

            for nimi in uniikit_striimaajat:
                tulos = await tarkista_striimaaja(session, nimi, token)
                on_livessa = tulos is not None
                
                tila_doc = await tilat_col.find_one({"_id": nimi})
                aiempi_tila = tila_doc["tila"] if tila_doc else "offline"

                if on_livessa:
                    uusi_tila = True
                    if bot.ensimmainen_kierros: uusi_tila = False

                    if aiempi_tila == "offline" and uusi_tila:
                        print(f"🚀 {nimi} aloitti liven!")
                        for pid, tiedot in server_map.items():
                            if nimi in tiedot.get("striimaajat", []):
                                kanava_id = tiedot.get("kanava_id")
                                if kanava_id:
                                    kanava = bot.get_channel(kanava_id)
                                    if kanava:
                                        kustomoitu = tiedot.get("live_viesti", "@everyone {nimi} aloitti striimin!")
                                        viesti_teksti = kustomoitu.replace("{nimi}", nimi).replace("{peli}", tulos["peli"])
                                        embed = discord.Embed(title=f"{nimi} on LIVE!", url=f"https://twitch.tv/{nimi}", color=0x9146FF)
                                        embed.description = f"**{tulos['otsikko']}**"
                                        embed.set_image(url=tulos["kuva"])
                                        embed.add_field(name="Peli", value=tulos["peli"])
                                        try:
                                            await kanava.send(content=viesti_teksti, embed=embed)
                                        except: pass
                    if aiempi_tila != "live":
                        await tilat_col.update_one({"_id": nimi}, {"$set": {"tila": "live"}}, upsert=True)
                
                else:
                    if aiempi_tila == "live":
                        print(f"🏁 {nimi} lopetti.")
                        if not bot.ensimmainen_kierros:
                            for pid, tiedot in server_map.items():
                                if nimi in tiedot.get("striimaajat", []):
                                    kanava_id = tiedot.get("kanava_id")
                                    if kanava_id:
                                        kanava = bot.get_channel(kanava_id)
                                        if kanava:
                                            embed = discord.Embed(description=f"🏁 **{nimi}** lopetti lähetyksen.", color=0x2B2D31)
                                            try: await kanava.send(embed=embed)
                                            except: pass
                        await tilat_col.update_one({"_id": nimi}, {"$set": {"tila": "offline"}}, upsert=True)

    except Exception as e:
        print(f"⚠️ Loop error: {e}")
    
    bot.ensimmainen_kierros = False

# --- KÄYNNISTYS ---

if __name__ == "__main__":
    if not DISCORD_BOT_TOKEN:
        print("⚠️ VIRHE: DISCORD_TOKEN puuttuu!")
    else:
        keep_alive() # Käynnistää web-palvelimen taustalle
        print("🌐 Keep-alive palvelin käynnistetty.")
        bot.run(DISCORD_BOT_TOKEN)
