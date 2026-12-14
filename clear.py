import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

load_dotenv()

# Käytä intents.all(), jotta tyhjennys onnistuu varmasti
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"✅ Yhdistetty: {bot.user}")
    print("🧹 Tyhjennetään komennot...")
    
    # Tyhjentää globaalit komennot
    bot.tree.clear_commands(guild=None)
    
    # Synkronoi tyhjän listan Discordiin
    await bot.tree.sync()
    
    print("✨ Kaikki komennot tyhjennetty!")
    await bot.close()

# Käytä .env-tiedostossa olevaa muuttujaa
token = os.getenv("DISCORD_TOKEN")
if token:
    bot.run(token)
else:
    print("❌ DISCORD_TOKEN puuttuu .env-tiedostosta!")