import discord
from discord.ext import commands, tasks
import aiohttp
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")

TARGET_ROLE_NAME = "Striimaajat" # Tämä rooli pitää olla niillä, keitä seurataan Discordissa

# Botin alustus
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# Tietokannan alustus
db_client = AsyncIOMotorClient(MONGO_URL)
db = db_client["terasbot_db"]
config_col = db["server_config"]
twitch_col = db["twitch_channels"]
kick_col = db["kick_channels"]

active_streams = {} # Tallentaa lähetettyjen viestien ID:t
bot.session = None

# --- APUFUNKTIOT ---
async def hae_config(guild_id):
    doc = await config_col.find_one({"guild_id": guild_id})
    if not doc:
        return {"channel": "livessä", "ping_role": "jäsen", "live_role": None}
    return doc

async def hae_twitch_token():
    url = "https://id.twitch.tv/oauth2/token"
    params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
    try:
        async with bot.session.post(url, params=params) as resp:
            data = await resp.json()
            return data.get("access_token")
    except: return None

async def tarkista_kick_api(nimi):
    url = f"https://kick.com/api/v1/channels/{nimi}"
    try:
        async with bot.session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                if data.get("livestream"):
                    ls = data["livestream"]
                    return {
                        "live": True, "user": data["user"]["username"],
                        "title": ls["session_title"], "url": f"https://kick.com/{nimi}",
                        "game": ls["categories"][0]["name"] if ls["categories"] else "Kick",
                        "img": data["user"]["profile_pic"]
                    }
    except: pass
    return {"live": False}

# --- KOMENNOT ---
@bot.command()
async def ohje(ctx):
    embed = discord.Embed(title="TeräsBot v2.2 – Ohjeet", color=0x2ecc71)
    
    asetukset_teksti = (
        "⚙️ **ASETUKSET (Admin)**\n"
        "`!aseta_kanava #kanava` - Minne ilmoitukset menevät\n"
        "`!aseta_rooli @rooli` - Ketä pingataan (esim. @jäsen)\n"
        "`!aseta_liverooli @rooli` - Rooli, joka annetaan liven ajaksi.\n"
        "> ⚠️ **TÄRKEÄÄ:** Jotta liverooli toimii, TeräsBotin oman roolin täytyy olla palvelimen asetuksissa ylempänä kuin annettava rooli!\n\n"
    )
    
    embed.description = asetukset_teksti
    embed.add_field(name="💜 Twitch", value="`!twitch_lisaa [nimi]`\n`!twitch_poista [nimi]`", inline=True)
    embed.add_field(name="💚 Kick", value="`!kick_lisaa [nimi]`\n`!kick_poista [nimi]`", inline=True)
    embed.add_field(name="📋 Yleiset", value="`!lista` - Näytä kaikki seurattavat", inline=False)
    
    embed.set_footer(text="TeräsBot - Automaattinen striimivahti")
    await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(administrator=True)
async def aseta_kanava(ctx, kanava: discord.TextChannel):
    await config_col.update_one({"guild_id": ctx.guild.id}, {"$set": {"channel": kanava.name}}, upsert=True)
    await ctx.send(f"✅ Ilmoituskanavaksi asetettu: {kanava.mention}")

@bot.command()
@commands.has_permissions(administrator=True)
async def aseta_rooli(ctx, rooli: discord.Role):
    await config_col.update_one({"guild_id": ctx.guild.id}, {"$set": {"ping_role": rooli.name}}, upsert=True)
    await ctx.send(f"✅ Pingattavaksi rooliksi asetettu: **{rooli.name}**")

@bot.command()
@commands.has_permissions(administrator=True)
async def aseta_liverooli(ctx, rooli: discord.Role):
    await config_col.update_one({"guild_id": ctx.guild.id}, {"$set": {"live_role": rooli.name}}, upsert=True)
    await ctx.send(f"✅ Livenä-rooliksi (annetaan striimin ajaksi) asetettu: **{rooli.name}**\n*(Huom: Varmista, että TeräsBotin oma rooli on asetuksissa tämän roolin yläpuolella!)*")

@bot.command()
@commands.has_permissions(administrator=True)
async def twitch_lisaa(ctx, nimi: str):
    await twitch_col.update_one({"nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower()}}, upsert=True)
    await ctx.send(f"💜 Twitch-kanava **{nimi}** lisätty seurantaan!")

@bot.command()
@commands.has_permissions(administrator=True)
async def twitch_poista(ctx, nimi: str):
    await twitch_col.delete_one({"nimi": nimi.lower()})
    await ctx.send(f"🗑️ Twitch-kanava **{nimi}** poistettu.")

@bot.command()
@commands.has_permissions(administrator=True)
async def kick_lisaa(ctx, nimi: str):
    await kick_col.update_one({"nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower()}}, upsert=True)
    await ctx.send(f"💚 Kick-kanava **{nimi}** lisätty seurantaan!")

@bot.command()
@commands.has_permissions(administrator=True)
async def kick_poista(ctx, nimi: str):
    await kick_col.delete_one({"nimi": nimi.lower()})
    await ctx.send(f"🗑️ Kick-kanava **{nimi}** poistettu.")

@bot.command()
async def lista(ctx):
    t_nimet = [doc["nimi"] async for doc in twitch_col.find({})]
    k_nimet = [doc["nimi"] async for doc in kick_col.find({})]
    emb = discord.Embed(title="Seurattavat kanavat", color=0x2ecc71)
    if t_nimet: emb.add_field(name="💜 Twitch", value="\n".join(t_nimet), inline=True)
    if k_nimet: emb.add_field(name="💚 Kick", value="\n".join(k_nimet), inline=True)
    if not t_nimet and not k_nimet: emb.description = "Ei seurattavia kanavia."
    await ctx.send(embed=emb)

# --- PÄÄLOOPPI ---
@tasks.loop(seconds=60)
async def main_loop():
    if not bot.session: bot.session = aiohttp.ClientSession()
    
    t_token = await hae_twitch_token()
    t_nimet = [doc["nimi"] async for doc in twitch_col.find({})]
    k_nimet = [doc["nimi"] async for doc in kick_col.find({})]
    
    loytyneet = {}

    # 1. Twitch API haku
    if t_token and t_nimet:
        url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in t_nimet])
        headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
        try:
            async with bot.session.get(url, headers=headers) as resp:
                data = await resp.json()
                for s in data.get("data", []):
                    img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
                    loytyneet[f"twitch-{s['user_login']}"] = (s['title'], s['game_name'], f"https://twitch.tv/{s['user_login']}", img, s['user_name'], 0x9146FF)
        except: pass

    # 2. Kick API haku
    for knimi in k_nimet:
        res = await tarkista_kick_api(knimi)
        if res["live"]:
            loytyneet[f"kick-{knimi}"] = (res["title"], res["game"], res["url"], res["img"], res["user"], 0x53fc18)

    # 3. Discord Activity & Roolien hallinta
    for guild in bot.guilds:
        conf = await hae_config(guild.id)
        chan = discord.utils.get(guild.text_channels, name=conf.get("channel"))
        ping_role = discord.utils.get(guild.roles, name=conf.get("ping_role"))
        live_role = discord.utils.get(guild.roles, name=conf.get("live_role")) if conf.get("live_role") else None
        watch_role = discord.utils.get(guild.roles, name=TARGET_ROLE_NAME)
        
        if watch_role:
            for m in watch_role.members:
                is_streaming = False
                for act in m.activities:
                    if isinstance(act, discord.Streaming):
                        is_streaming = True
                        img = ""
                        if act.assets:
                            large_img = act.assets.get('large_image', '')
                            if large_img.startswith("twitch:"):
                                user = large_img.replace('twitch:', '')
                                img = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{user}-1280x720.jpg"
                        loytyneet[f"discord-{m.id}"] = (act.name, act.game, act.url, img, m.display_name, 0x9146FF)
                
                # Dynaaminen roolin antaminen / poistaminen
                if live_role:
                    try:
                        if is_streaming and live_role not in m.roles:
                            await m.add_roles(live_role)
                        elif not is_streaming and live_role in m.roles:
                            await m.remove_roles(live_role)
                    except Exception as e:
                        print(f"⚠️ Roolivirhe: {e}")

        # Viestien lähetys tälle palvelimelle
        for key, info in loytyneet.items():
            if key not in active_streams and chan:
                emb = discord.Embed(title=info[0], url=info[2], color=info[5])
                emb.set_author(name=f"{info[4]} on livenä!")
                emb.add_field(name="Peli", value=info[1] or "Striimi")
                if info[3]: emb.set_image(url=info[3])
                
                ping = ping_role.mention if ping_role else ""
                try:
                    msg = await chan.send(content=f"{ping} **{info[4]}** aloitti striimin!", embed=emb)
                    active_streams[key] = msg.id
                except: pass

    # 4. Siivous: Poistetaan ilmoitus kun live päättyy
    for key in list(active_streams.keys()):
        if key not in loytyneet:
            try:
                m_id = active_streams.pop(key)
                for guild in bot.guilds:
                    conf = await hae_config(guild.id)
                    chan = discord.utils.get(guild.text_channels, name=conf.get("channel"))
                    if chan:
                        old_msg = await chan.fetch_message(m_id)
                        await old_msg.delete()
                        break
            except: pass

@bot.event
async def on_ready():
    if not bot.session: bot.session = aiohttp.ClientSession()
    print(f"✅ {bot.user} linjoilla - Versio 2.2 (Ohjeet päivitetty)")
    if not main_loop.is_running(): main_loop.start()

bot.run(DISCORD_TOKEN)
