import discord
from discord.ext import commands, tasks
import aiohttp
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from flask import Flask
import threading

load_dotenv()

# Konfiguraatio (Vain Twitch ja Kick jäljellä)
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
MONGO_URL = os.getenv("MONGO_URL")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
ADMIN_LOGI_ID = int(os.getenv("ADMIN_LOGI_ID"))

# Botin alustus
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Tietokanta
cluster = AsyncIOMotorClient(MONGO_URL)
db = cluster["striimibotti"]
collection = db["seurattavat"]
settings = db["asetukset"]

# Flask-palvelin Renderiä varten
app = Flask(__name__)
@app.route('/')
def home(): return "Botti on päällä!"

def run_flask():
    app.run(host='0.0.0.0', port=int(os.getenv("PORT", 8080)))

# --- APUFUNKTIOT ---

async def hae_twitch_token():
    url = f"https://id.twitch.tv/oauth2/token?client_id={TWITCH_ID}&client_secret={TWITCH_SECRET}&grant_type=client_credentials"
    async with aiohttp.ClientSession() as session:
        async with session.post(url) as resp:
            data = await resp.json()
            return data.get("access_token")

async def tarkista_twitch(nimi, token):
    url = f"https://api.twitch.tv/helix/streams?user_login={nimi}"
    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as resp:
            data = await resp.json()
            if data.get("data"):
                s = data["data"][0]
                return {"live": True, "otsikko": s["title"], "peli": s["game_name"], "kuva": s["thumbnail_url"].format(width=1280, height=720)}
            return {"live": False}

async def tarkista_kick(nimi):
    url = f"https://kick.com/api/v1/channels/{nimi}"
    headers = {"User-Agent": "Mozilla/5.0"}
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("livestream"):
                        ls = data["livestream"]
                        return {"live": True, "otsikko": ls["session_title"], "peli": ls["categories"][0]["name"], "kuva": ls["thumbnail"]["url"]}
                return {"live": False}
        except:
            return {"live": False}

# --- LOOPPI ---

@tasks.loop(seconds=60)
async def tarkistus_looppi():
    token = await hae_twitch_token()
    cursor = collection.find({})
    
    async for kanava in cursor:
        tulos = None
        url = ""
        vari = discord.Color.purple()
        
        if kanava["alusta"] == "twitch":
            tulos = await tarkista_twitch(kanava["nimi"], token)
            url = f"https://twitch.tv/{kanava['nimi']}"
            vari = discord.Color.purple()
        elif kanava["alusta"] == "kick":
            tulos = await tarkista_kick(kanava["nimi"])
            url = f"https://kick.com/{kanava['nimi']}"
            vari = discord.Color.green()

        if tulos and tulos["live"]:
            if not kanava.get("on_livenä", False):
                # Lähetetään ilmoitus
                guild_settings = await settings.find_one({"guild_id": kanava["guild_id"]})
                channel_id = guild_settings.get("ilmoitus_kanava") if guild_settings else None
                rooli_id = guild_settings.get("rooli_id") if guild_settings else None
                
                if channel_id:
                    discord_kanava = bot.get_channel(channel_id)
                    if discord_kanava:
                        embed = discord.Embed(title=tulos["otsikko"], url=url, color=vari)
                        embed.set_author(name=f"{kanava['nimi']} on nyt livenä!", icon_url=bot.user.avatar.url)
                        embed.add_field(name="Kategoria", value=tulos["peli"], inline=True)
                        embed.set_image(url=tulos["kuva"])
                        
                        content = f"<@&{rooli_id}>" if rooli_id else ""
                        await discord_kanava.send(content=content, embed=embed)
                
                await collection.update_one({"_id": kanava["_id"]}, {"$set": {"on_livenä": True}})
        else:
            await collection.update_one({"_id": kanava["_id"]}, {"$set": {"on_livenä": False}})

# --- KOMENNOT ---

@bot.command()
async def ohje(ctx):
    embed = discord.Embed(title="📢 Striimibotin Ohjeet", color=discord.Color.blue())
    embed.add_field(name="⚙️ Admin", value="`!aseta_rooli @rooli` - Valitse pingattava rooli.\n`!poista [nimi]` - Poista kanava seurannasta.\n`!lista` - Näytä kaikki seurattavat.", inline=False)
    embed.add_field(name="➕ Lisää seurattavia", value="💜 `!twitch_lisaa [nimi]` - Lisää Twitch-kanava.\n💚 `!kick_lisaa [nimi]` - Lisää Kick-kanava.", inline=False)
    await ctx.send(embed=embed)

@bot.command()
async def twitch_lisaa(ctx, nimi: str):
    # Lasketaan nykyiset kanavat tällä palvelimella
    count = await collection.count_documents({"guild_id": ctx.guild.id})
    
    if count >= 75:
        return await ctx.send("❌ Tällä palvelimella on jo 75 seurattavaa kanavaa. Se on maksimimäärä vakauden takaamiseksi.")

    await collection.insert_one({"guild_id": ctx.guild.id, "nimi": nimi.lower(), "alusta": "twitch", "on_livenä": False})
    await ctx.send(f"💜 Lisätty Twitch-kanava **{nimi}** seurantaan! ({count + 1}/75)")

@bot.command()
async def kick_lisaa(ctx, nimi: str):
    # Lasketaan nykyiset kanavat tällä palvelimella
    count = await collection.count_documents({"guild_id": ctx.guild.id})
    
    if count >= 75:
        return await ctx.send("❌ Tällä palvelimella on jo 75 seurattavaa kanavaa. Se on maksimimäärä vakauden takaamiseksi.")

    await collection.insert_one({"guild_id": ctx.guild.id, "nimi": nimi.lower(), "alusta": "kick", "on_livenä": False})
    await ctx.send(f"💚 Lisätty Kick-kanava **{nimi}** seurantaan! ({count + 1}/75)")

@bot.command()
async def aseta_rooli(ctx, rooli: discord.Role):
    await settings.update_one({"guild_id": ctx.guild.id}, {"$set": {"rooli_id": rooli.id, "ilmoitus_kanava": ctx.channel.id}}, upsert=True)
    await ctx.send(f"✅ Ilmoitukset lähetetään tälle kanavalle ja pingataan roolia **{rooli.name}**.")

@bot.command()
async def lista(ctx):
    cursor = collection.find({"guild_id": ctx.guild.id})
    teksti = ""
    count = 0
    async for k in cursor:
        emoji = "💜" if k["alusta"] == "twitch" else "💚"
        teksti += f"{emoji} {k['nimi']} ({k['alusta']})\n"
        count += 1
    
    embed = discord.Embed(title="Seurattavat kanavat", description=teksti or "Ei seurattavia kanavia.", color=discord.Color.blue())
    embed.set_footer(text=f"Käytössä {count}/75 paikkaa")
    await ctx.send(embed=embed)

@bot.event
async def on_ready():
    print(f"✅ Botti {bot.user.name} on päällä!")
    tarkistus_looppi.start()

# Käynnistys
threading.Thread(target=run_flask).start()
bot.run(DISCORD_TOKEN)
