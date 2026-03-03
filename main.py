import discord
from discord.ext import commands
import os
import asyncio
import time
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import logging

# 1. Ladataan ympäristömuuttujat heti ensimmäisenä
load_dotenv()

# 2. Loggausasetukset
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        # Määritetään Intentsit laajasti, jotta kaikki toiminnot (kuten tervetuloviestit) toimivat
        intents = discord.Intents.default()
        intents.members = True          # Tarvitaan tervetuloviesteihin ja roolitukseen
        intents.message_content = True  # Tarvitaan viestien lukemiseen (purgaus yms.)
        intents.presences = True        # Tarvitaan striimitilan seuraamiseen

        super().__init__(
            command_prefix="!", 
            intents=intents,
            help_command=None
        )
        # Tallennetaan käynnistysaika Uptimea varten
        self.start_time = time.time()

    async def setup_hook(self):
        """Suoritetaan kerran botin käynnistyessä: Tietokanta ja Moduulien lataus."""
        
        # --- TIETOKANTAYHTEYS ---
        mongo_uri = os.getenv("MONGODB_URI")
        
        if not mongo_uri:
            logger.critical("❌ MONGODB_URI puuttuu ympäristömuuttujista!")
            return

        try:
            # Luodaan yhteys
            self.db_client = AsyncIOMotorClient(mongo_uri)
            # Pakotetaan yhteysyritys pingillä
            await self.db_client.admin.command('ping')
            
            self.db = self.db_client["terasbot_db"]
            self.config_col = self.db["config"]
            logger.info("🗄️ Tietokantayhteys muodostettu onnistuneesti.")
        except Exception as e:
            logger.error(f"❌ Tietokantavirhe: {e}")
            return

        # --- MODUULIEN LATAUS ---
        kansio = "cogs" 
        if os.path.exists(f'./{kansio}'):
            for filename in os.listdir(f'./{kansio}'):
                if filename.endswith('.py') and not filename.startswith('__'):
                    try:
                        await self.load_extension(f"{kansio}.{filename[:-3]}")
                        logger.info(f"✅ Moduuli ladattu: {kansio}.{filename[:-3]}")
                    except Exception as e:
                        logger.error(f"❌ Virhe moduulissa {filename}: {e}")
        else:
            logger.warning(f"⚠️ Kansiota '{kansio}' ei löytynyt!")

    async def on_ready(self):
        """Suoritetaan kun botti on yhdistänyt Discordiin."""
        logger.info(f"🚀 Botti on online: {self.user.name}")
        
        # --- AUTOMAATTINEN SYNKRONOINTI ---
        # Tämä pakottaa kaikki Cog-tiedostoista löytyvät Slash-komennot näkyviin heti
        try:
            logger.info("🔄 Aloitetaan komentojen synkronointi...")
            synced = await self.tree.sync()
            logger.info(f"✅ Synkronoitu {len(synced)} sovelluskomentoa Discordiin.")
        except Exception as e:
            logger.error(f"❌ Synkronointivirhe: {e}")
            
        # Asetetaan botin tila
        await self.change_presence(activity=discord.Game(name="Hallitsen palvelinta 🛠️"))

# --- KÄYNNISTYSLOGIIKKA ---
async def start_bot():
    # Varmistetaan että token löytyy
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        logger.error("❌ DISCORD_TOKEN puuttuu asetuksista!")
        return

    bot = TerasBot()
    
    # Käynnistetään botti
    async with bot:
        try:
            await bot.start(token)
        except discord.LoginFailure:
            logger.error("❌ DISCORD_TOKEN on virheellinen!")
        except Exception as e:
            logger.error(f"❌ Odottamaton virhe käynnistyksessä: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(start_bot())
    except KeyboardInterrupt:
        logger.info("👋 Botti sammutettu käyttäjän toimesta.")
