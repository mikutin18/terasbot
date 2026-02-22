import discord
from discord.ext import commands, tasks
import aiohttp
import os
import json
import threading
from flask import Flask

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")

TARGET_ROLE_NAME = "Striimaajat"
PING_ROLE_NAME = "jäsen"
TARGET_CHANNEL_NAME = "livessä"
MANUAL_FILE = "manuaaliset.json"

# Botin alustus
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Muisti: { "tunniste": viesti_id }
active_streams = {}

# --- APUFUNKTIOT ---

def lataa_manuaaliset():
    if os.path.exists(MANUAL_FILE):
        with open(MANUAL_FILE, "r") as f: return json.load(f)
    return []

def tallenna_manuaaliset(lista):
    with open(MANUAL_FILE, "w") as f: json.dump(lista, f)

async def hae_twitch_token():
    url = f"https://id.twitch.tv/oauth2/token?client_id={TWITCH_ID}&client_secret={TWITCH_SECRET}&grant_type=client_credentials"
    async with aiohttp.ClientSession() as session:
        async with session.post(url) as resp:
            data = await resp.json()
            return data.get("access_token")

async def tarkista_twitch_api(nimet, token):
    if not nimet: return []
    url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in nimet])
    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as resp:
            data = await resp.json()
            return data.get("data", [])

# Flask-palvelin
app = Flask(__name__)
@app.route('/')
def home(): return "Botti on käynnissä!"

# --- KOMENNOT ---

@bot.command()
async def lisaa(ctx, nimi: str):
    """Lisää Twitch-nimen seurantaan (vaatii admin-oikeudet)."""
    if not ctx.author.guild_permissions.administrator: return
    nimet = lataa_manuaaliset()
    nimi = nimi.lower()
    if nimi not in nimet:
        nimet.append(nimi)
        tallenna_manuaaliset(nimet)
        await ctx.send(f"✅ **{nimi}** lisätty Twitch-seurantaan!")
    else:
        await ctx.send("ℹ️ Nimi on jo listalla.")

@bot.command()
async def poista(ctx, nimi: str):
    """Poistaa nimen manuaalisesta seurannasta."""
    if not ctx.author.guild_permissions.administrator: return
    nimet = lataa_manuaaliset()
    if nimi.lower() in nimet:
        nimet.remove(nimi.lower())
        tallenna_manuaaliset(nimet)
        await ctx.send(f"🗑️ **{nimi}** poistettu.")

@bot.command()
async def ohje(ctx):
    embed = discord.Embed(title="📢 TeräsBot Ohjeet", color=discord.Color.blue())
    embed.add_field(name="🎮 Automaatio", value=f"Seuraa kaikkia, joilla on **{TARGET_ROLE_NAME}**-rooli.", inline=False)
    embed.add_field(name="➕ Manuaalinen (Admin)", value="`!lisaa [nimi]` - Seuraa nimeä suoraan Twitchistä.\n`!poista [nimi]` - Poista seuranta.", inline=False)
    await ctx.send(embed=embed)

# --- LOOPPI ---

@tasks.loop(seconds=30)
async def stream_check_loop():
    token = await hae_twitch_token()
    manuaaliset_nimet = lataa_manuaaliset()
    api_tulokset = await tarkista_twitch_api(manuaaliset_nimet, token)

    for guild in bot.guilds:
        channel = discord.utils.get(guild.text_channels, name=TARGET_CHANNEL_NAME)
        watch_role = discord.utils.get(guild.roles, name=TARGET_ROLE_NAME)
        ping_role = discord.utils.get(guild.roles, name=PING_ROLE_NAME)
        if not channel: continue

        loytyneet_livenä = {} # {user_key: (otsikko, peli, url, kuva, nimi)}

        # 1. TARKISTA ROOLILAISET (Discord Presence)
        if watch_role:
            for m in watch_role.members:
                for act in m.activities:
                    if isinstance(act, discord.Streaming):
                        img = act.assets.get('large_image', '')
                        if img.startswith("twitch:"):
                            img = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{img.replace('twitch:', '')}-1280x720.jpg"
                        loytyneet_livenä[f"discord-{m.id}"] = (act.name, act.game, act.url, img, m.display_name)

        # 2. TARKISTA MANUAALISET (Twitch API)
        for s in api_tulokset:
            user_login = s['user_login'].lower()
            img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
            loytyneet_livenä[f"api-{user_login}"] = (s['title'], s['game_name'], f"https://twitch.tv/{user_login}", img, s['user_name'])

        # ILMOITUKSET JA SIIVOUS
        # Lähetys
        for key, info in loytyneet_livenä.items():
            if key not in active_streams:
                emb = discord.Embed(title=info[0], url=info[2], color=discord.Color.purple())
                emb.set_author(name=f"{info[4]} on livenä!")
                emb.add_field(name="Peli", value=info[1])
                emb.set_image(url=info[3])
                msg = await channel.send(content=f"{ping_role.mention if ping_role else ''} {info[4]} aloitti!", embed=emb)
                active_streams[key] = msg.id

        # Poisto
        for key in list(active_streams.keys()):
            if key not in loytyneet_livenä:
                try:
                    m_id = active_streams.pop(key)
                    old_msg = await channel.fetch_message(m_id)
                    await old_msg.delete()
                except: pass

@bot.event
async def on_ready():
    print(f"✅ Botti {bot.user} valmis.")
    if not stream_check_loop.is_running(): stream_check_loop.start()

if __name__ == "__main__":
    threading.Thread(target=lambda: app.run(host='0.0.0.0', port=int(os.getenv("PORT", 8080))), daemon=True).start()
    bot.run(DISCORD_TOKEN)
