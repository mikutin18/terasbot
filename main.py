import discord
from discord.ext import commands
import os
import asyncio
import time
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import logging

# 1. Ladataan ympäristömuuttujat
load_dotenv()

# 2. Loggausasetukset (Näyttää virheet ja tärkeät tiedot)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        # Intentsit: Tarvitaan tervetuloviesteihin, rooleihin ja striimitilan seuraamiseen
        intents = discord.Intents.default()
        intents.members = True          
        intents.message_content = True  
        intents.presences = True        

        super().__init__(
            command_prefix="!", 
            intents=intents,
            help_command=None
        )
        self.start_time = time.time()

    async def setup_hook(self):
        """Tietokantayhteyden muodostus ja moduulien lataus."""
        
        # --- TIETOKANTAYHTEYS ---
        mongo_uri = os.getenv("MONGO_URL") # Varmista että tämä vastaa .env tiedostoasi
        if not mongo_uri:
            logger.critical("❌ MONGO_URL puuttuu ympäristömuuttujista!")
            return

        try:
            self.db_client = AsyncIOMotorClient(mongo_uri)
            await self.db_client.admin.command('ping')
            self.db = self.db_client["terasbot_db"]
            self.config_col = self.db["config"]
            logger.info("🗄️ Tietokantayhteys kunnossa.")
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
                        logger.info(f"✅ Moduuli ladattu: {filename}")
                    except Exception as e:
                        logger.error(f"❌ VIRHE moduulissa {filename}: {e}")
        else:
            logger.warning(f"⚠️ Kansiota '{kansio}' ei löytynyt!")

    async def on_ready(self):
        """Kun botti on yhdistetty ja komennot synkronoidaan."""
        logger.info(f"🚀 Botti online: {self.user.name}")

        # --- DEBUG-LISTAUS (Näyttää kaikki rekisteröidyt komennot) ---
        all_commands = [cmd.name for cmd in self.tree.get_commands()]
        logger.info(f"🔍 Löydettyjä komentoja: {len(all_commands)} kpl")
        logger.info(f"📋 Lista: {', '.join(all_commands)}")

        # --- SYNKRONOINTI DISCORDIIN ---
        try:
            logger.info("🔄 Synkronoidaan komentoja Discordiin...")
            synced = await self.tree.sync()
            logger.info(f"✅ Synkronoitu {len(synced)} komentoa globaalisti!")
        except Exception as e:
            logger.error(f"❌ Synkronointivirhe: {e}")
            
        await self.change_presence(activity=discord.Game(name="Hallitsen palvelinta 🛠️"))

# --- KÄYNNISTYS ---
async def start_bot():
    token = os.getenv("TOKEN") # Varmista että .env tiedostossa on TOKEN
    if not token:
        logger.error("❌ TOKEN puuttuu asetuksista!")
        return

    bot = TerasBot()
    async with bot:
        try:
            await bot.start(token)
        except Exception as e:
            logger.error(f"❌ Käynnistysvirhe: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(start_bot())
    except KeyboardInterrupt:
        logger.info("👋 Sammutettu.")
