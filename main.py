import os
import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
import asyncio
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# 1. Loggaus ja ympäristömuuttujat
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')
load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
MONGO_URL = os.getenv("MONGO_URL")

class TerasBot(commands.AutoShardedBot):
    def __init__(self):
        # Tarvitaan members-intent tervetuloviesteihin ja roolien hakuun
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True 
        
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        # Alustetaan muuttujat, jotka täytetään setup_hookissa
        self.session = None
        self.db_client = None
        self.config_col = None
        self.twitch_col = None
        self.sent_alerts_col = None

    async def setup_hook(self):
        """Botin alustustoiminnot ennen käynnistystä."""
        
        # AIOHTTP-sessio API-kutsuja varten
        if self.session is None:
            self.session = aiohttp.ClientSession()

        # MongoDB-yhteys
        if self.db_client is None:
            self.db_client = AsyncIOMotorClient(MONGO_URL)
            db = self.db_client["terasbot_db"]
            
            # Määritetään kokoelmat botin alle, jotta Cogs pääsevät niihin käsiksi
            self.config_col = db["server_config"]
            self.twitch_col = db["twitch_channels"]
            self.sent_alerts_col = db["sent_alerts"]
            logger.info("✅ Tietokantayhteys luotu.")

        # Ladataan laajennukset (Cogs)
        await self.load_cogs()

    async def load_cogs(self):
        """Lataa kaikki .py tiedostot cogs-kansiosta."""
        cogs_dir = './cogs'
        if not os.path.exists(cogs_dir):
            os.makedirs(cogs_dir)
            logger.warning("📁 Luotiin puuttuva 'cogs' kansio.")
            return

        for filename in os.listdir(cogs_dir):
            if filename.endswith('.py'):
                try:
                    await self.load_extension(f'cogs.{filename[:-3]}')
                    logger.info(f"📦 Ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe ladattaessa {filename}: {e}")

    async def on_ready(self):
        logger.info(f"🤖 Kirjauduttu sisään: {self.user} (ID: {self.user.id})")
        
        # Synkronoidaan slash-komennot automaattisesti käynnistyksessä
        try:
            synced = await self.tree.sync()
            logger.info(f"⚡ Synkronoitu {len(synced)} slash-komentoa.")
        except Exception as e:
            logger.error(f"❌ Slash-synkronointi epäonnistui: {e}")

    async def close(self):
        """Suljetaan sessiot siististi sammutuksessa."""
        if self.session:
            await self.session.close()
        if self.db_client:
            self.db_client.close()
        await super().close()

# Luodaan botti-instanssi
bot = TerasBot()

# --- Globaalit komennot (jotka eivät ole Cogeissa) ---

@bot.tree.command(name="ping", description="Tarkista botin viive")
async def ping(interaction: discord.Interaction):
    latency = round(bot.latency * 1000)
    await interaction.response.send_message(f"🏓 Pong! Viive: `{latency}ms`", ephemeral=True)

@bot.tree.command(name="sync", description="Pakota komentojen synkronointi (Vain Admin)")
@app_commands.checks.has_permissions(administrator=True)
async def sync_command(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    try:
        synced = await bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Virhe: {e}", ephemeral=True)

# Käynnistys
if __name__ == "__main__":
    if not DISCORD_TOKEN:
        logger.critical("❌ DISCORD_TOKEN puuttuu ympäristömuuttujista!")
    else:
        bot.run(DISCORD_TOKEN)
