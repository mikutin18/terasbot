import discord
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
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True 
    t.start()

# --- ALUSTUS ---
load_dotenv()

TWITCH_CLIENT_ID = os.getenv("TWITCH_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_SECRET")
DISCORD_BOT_TOKEN = os.getenv("DISCORD_TOKEN")
MONGO_CONNECTION_STRING = os.getenv("MONGO_URL")

intents = discord.Intents.default()
intents.message_content = True
intents.presences = True 
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

# Tietokantayhteys
mongo_client = AsyncIOMotorClient(MONGO_CONNECTION_STRING)
db = mongo_client["twitch_botti_db"]
asetukset_col = db["asetukset"]
tilat_col = db["tilat"]

bot.twitch_state = {"token": None, "vanhenee": None}
bot.ensimmainen_kierros = True

# --- APUFUNKTIOT ---

def pilko_listaan(lista, koko):
    for i in range(0, len(lista), koko):
        yield lista[i:i + koko]

async def hae_uusi_twitch_token(session):
    nykyinen_aika = datetime.datetime.now()
    if bot.twitch_state["token"] and bot.twitch_state["vanhenee"]:
        if nykyinen_aika < bot.twitch_state["vanhenee"]:
            return bot.twitch_state["token"]

    url = "https://id.twitch.tv/oauth2/token"
    tiedot = {"client_id": TWITCH_CLIENT_ID, "client_secret": TWITCH_CLIENT_SECRET, "grant_type": "client_credentials"}
    
    try:
        async with session.post(url, data=tiedot) as res:
            if res.status == 200:
                data = await res.json()
                bot.twitch_state["token"] = data["access_token"]
                bot.twitch_state["vanhenee"] = nykyinen_aika + datetime.timedelta(seconds=data["expires_in"] - 60)
                return bot.twitch_state["token"]
    except: return None

# --- TAPAHTUMAT ---

@bot.event
async def on_ready():
    print(f"✅ Kirjauduttu: {bot.user} - Monikanavatuki päällä")
    if not tarkistuskierros.is_running():
        tarkistuskierros.start()

def on_yllapitaja(ctx):
    return ctx.author.guild_permissions.administrator

# --- KOMENNOT ---

@bot.command(name="ohje")
async def ohje(ctx):
    embed = discord.Embed(title="📢 Striimibotti Monikanava-tuella", color=0x9146FF)
    embed.add_field(name="➕ !lisää [nimi]", value="Lisää striimaajan seurantaan **tälle kanavalle**.", inline=False)
    embed.add_field(name="🗑️ !poista [nimi]", value="Poistaa striimaajan tältä palvelimelta.", inline=False)
    embed.add_field(name="📋 !lista", value="Näyttää kaikki striimaajat ja heidän kanavansa.", inline=False)
    embed.add_field(name="💬 !viesti / !loppuviesti", value="Muokkaa ilmoituksia (kuten ennen).", inline=False)
    embed.set_footer(text="Vinkki: Voit lisätä saman striimaajan eri kanaville eri palvelimilla.")
    await ctx.send(embed=embed)

@bot.command(name="lisää")
async def lisaa_striimaaja(ctx, nimi: str = None):
    if not on_yllapitaja(ctx): return
    if not nimi: return await ctx.send("⚠️ Anna nimi. Esim: `!lisää ninja`")
    
    nimi = nimi.lower()
    uusi_seuranta = {"nimi": nimi, "kanava_id": ctx.channel.id}
    
    # Poistetaan vanha (varmistetaan ettei tule tuplia samalle nimelle)
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$pull": {"striimaajat_v2": {"nimi": nimi}}})
    # Lisätään uusi seuranta kanavatietoineen
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"striimaajat_v2": uusi_seuranta}}, upsert=True)
    await tilat_col.update_one({"_id": nimi}, {"$setOnInsert": {"tila": "offline"}}, upsert=True)
    
    await ctx.send(f"✅ **{nimi}** ilmoitetaan jatkossa kanavalla {ctx.channel.mention}")

@bot.command(name="poista")
async def poista_striimaaja(ctx, nimi: str = None):
    if not on_yllapitaja(ctx): return
    if not nimi: return
    nimi = nimi.lower()
    res = await asetukset_col.update_one({"_id": ctx.guild.id}, {"$pull": {"striimaajat_v2": {"nimi": nimi}}})
    if res.modified_count > 0: await ctx.send(f"🗑️ Poistettu: **{nimi}**")

@bot.command(name="lista")
async def listaa_striimaajat(ctx):
    doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if not doc or "striimaajat_v2" not in doc or not doc["striimaajat_v2"]:
        return await ctx.send("📭 Ei seurattavia striimaajia.")

    teksti = ""
    for s in doc["striimaajat_v2"]:
        teksti += f"• `{s['nimi']}` -> <#{s['kanava_id']}>\n"
    
    embed = discord.Embed(title="Seurattavat striimaajat", description=teksti, color=0x00FF00)
    await ctx.send(embed=embed)

@bot.command(name="viesti")
async def aseta_viesti(ctx, *, uusi: str = None):
    if not on_yllapitaja(ctx): return
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"live_viesti": uusi}}, upsert=True)
    await ctx.send(f"✅ Viesti päivitetty.")

@bot.command(name="loppuviesti")
async def aseta_loppuviesti(ctx, *, uusi: str = None):
    if not on_yllapitaja(ctx): return
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"loppu_viesti": uusi}}, upsert=True)
    await ctx.send(f"✅ Loppuviesti päivitetty.")

@bot.command(name="nollaa")
async def nollaa(ctx):
    if not on_yllapitaja(ctx): return
    await asetukset_col.delete_one({"_id": ctx.guild.id})
    await ctx.send("💥 Kaikki nollattu.")

# --- TARKISTUSLOOPPI ---

@tasks.loop(seconds=60)
async def tarkistuskierros():
    try:
        async with aiohttp.ClientSession() as session:
            token = await hae_uusi_twitch_token(session)
            if not token: return
            
            cursor = asetukset_col.find({})
            palvelimet = await cursor.to_list(length=None)
            
            uniikit = set()
            for doc in palvelimet:
                for s in doc.get("striimaajat_v2", []): uniikit.add(s["nimi"])
            
            if not uniikit: return
            
            online_data = {}
            headers = {"Client-Id": TWITCH_CLIENT_ID, "Authorization": f"Bearer {token}"}
            for chunk in pilko_listaan(list(uniikit), 100):
                async with session.get("https://api.twitch.tv/helix/streams", headers=headers, params=[("user_login", n) for n in chunk]) as res:
                    if res.status == 200:
                        d = await res.json()
                        for s in d.get("data", []):
                            login = s["user_login"].lower()
                            online_data[login] = {"title": s["title"], "game": s["game_name"], "img": s["thumbnail_url"].replace("{width}x{height}", "1280x720"), "name": s["user_login"]}

            for nimi in uniikit:
                on_live = nimi in online_data
                tila_doc = await tilat_col.find_one({"_id": nimi})
                oli_live = (tila_doc["tila"] == "live") if tila_doc else False

                if on_live and not oli_live: # ALKOI
                    if not bot.ensimmainen_kierros:
                        s_info = online_data[nimi]
                        for doc in palvelimet:
                            for s in doc.get("striimaajat_v2", []):
                                if s["nimi"] == nimi:
                                    kanava = bot.get_channel(s["kanava_id"])
                                    if kanava:
                                        pohja = doc.get("live_viesti", "@everyone **{nimi}** on nyt LIVE! 🔴")
                                        txt = pohja.replace("{nimi}", s_info["name"]).replace("{peli}", s_info["game"])
                                        emb = discord.Embed(title=s_info["name"], url=f"https://twitch.tv/{s_info['name']}", color=0x9146FF)
                                        emb.description = f"**{s_info['title']}**"
                                        emb.set_image(url=s_info["img"])
                                        emb.add_field(name="Peli", value=s_info["game"])
                                        try: await kanava.send(content=txt, embed=emb)
                                        except: pass
                    await tilat_col.update_one({"_id": nimi}, {"$set": {"tila": "live"}}, upsert=True)
                
                elif not on_live and oli_live: # LOPPUI
                    if not bot.ensimmainen_kierros:
                        for doc in palvelimet:
                            for s in doc.get("striimaajat_v2", []):
                                if s["nimi"] == nimi:
                                    kanava = bot.get_channel(s["kanava_id"])
                                    if kanava:
                                        pohja = doc.get("loppu_viesti", f"🏁 **{nimi.capitalize()}** lopetti lähetyksen.")
                                        txt = pohja.replace("{nimi}", nimi.capitalize())
                                        try: await kanava.send(embed=discord.Embed(description=txt, color=0x2B2D31))
                                        except: pass
                    await tilat_col.update_one({"_id": nimi}, {"$set": {"tila": "offline"}}, upsert=True)
    except Exception as e: print(f"⚠️ Virhe: {e}")
    bot.ensimmainen_kierros = False

if __name__ == "__main__":
    keep_alive()
    bot.run(DISCORD_BOT_TOKEN)
