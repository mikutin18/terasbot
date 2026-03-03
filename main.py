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

# 2. Loggausasetukset
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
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
        
        # --- KORJAUS: Twitch-moduulin vaatima config-sanakirja ---
        self.config = {
            'twitch_client_id': os.getenv("TWITCH_CLIENT_ID"),
            'twitch_client_secret': os.getenv("TWITCH_CLIENT_SECRET")
        }

    async def setup_hook(self):
        """Suoritetaan botin käynnistyessä."""
        
        # --- TIETOKANTAYHTEYS ---
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        if not mongo_uri:
            logger.critical("❌ MONGO_URL puuttuu!")
            return

        try:
            self.db_client = AsyncIOMotorClient(mongo_uri)
            await self.db_client.admin.command('ping')
            self.db = self.db_client["terasbot_db"]
            logger.info("🗄️ Tietokantayhteys muodostettu.")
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
                        logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        """Kun botti on online."""
        # Synkronoidaan slash-komennot
        try:
            synced = await self.tree.sync()
            logger.info(f"🔄 Synkronoitu {len(synced)} slash-komentoa.")
        except Exception as e:
            logger.error(f"❌ Synkronointivirhe: {e}")

        print("\n" + "="*30)
        print("🤖 TERÄSBOT ON LIVENÄ!")
        print(f"👤 Käyttäjä: {self.user}")
        print(f"📡 MongoDB: Yhteys OK")
        print("="*30 + "\n")
        
        await self.change_presence(activity=discord.Game(name="Hallitsen palvelinta 🛠️"))

# --- KÄYNNISTYS ---
async def start_bot():
    token = os.getenv("TOKEN") or os.getenv("DISCORD_TOKEN")
    if not token:
        logger.error("❌ TOKEN puuttuu!")
        return

    bot = TerasBot()
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    try:
        asyncio.run(start_bot())
    except KeyboardInterrupt:
        logger.info("👋 Sammutettu.")import discord
from discord.ext import commands
import os
import asyncio
import time
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import logging

# 1. Ladataan ympäristömuuttujat .env-tiedostosta
load_dotenv()

# 2. Loggausasetukset
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        # Määritetään Intentsit laajasti
        intents = discord.Intents.default()
        intents.members = True          # Tervetuloviestit ja roolit
        intents.message_content = True  # Viestien luku/purgaus
        intents.presences = True        # Striimitilan seuraaminen

        super().__init__(
            command_prefix="!", 
            intents=intents,
            help_command=None
        )
        self.start_time = time.time()

    async def setup_hook(self):
        """Suoritetaan botin käynnistyessä: Tietokanta ja Moduulien lataus."""
        
        # --- TIETOKANTAYHTEYS ---
        # Käytetään ensisijaisesti MONGO_URL, mutta varalta myös MONGODB_URI
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        
        if not mongo_uri:
            logger.critical("❌ MONGO_URL puuttuu ympäristömuuttujista!")
            return

        try:
            self.db_client = AsyncIOMotorClient(mongo_uri)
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
                        logger.info(f"✅ Moduuli ladattu: {filename}")
                    except Exception as e:
                        logger.error(f"❌ VIRHE moduulissa {filename}: {e}")
        else:
            logger.warning(f"⚠️ Kansiota '{kansio}' ei löytynyt!")

    async def on_ready(self):
        """Suoritetaan kun botti on online."""
        logger.info(f"🚀 Botti on online: {self.user.name}")
        
        # --- DEBUG-LISTAUS ---
        # Haetaan kaikki botin löytämät komennot listaan
        all_commands = [cmd.name for cmd in self.tree.get_commands()]
        logger.info(f"🔍 Löydetyt komennot ({len(all_commands)} kpl):")
        logger.info(f"📋 Lista: {', '.join(all_commands)}")
        
        # --- SYNKRONOINTI ---
        try:
            logger.info("🔄 Synkronoidaan komentoja Discordiin...")
            synced = await self.tree.sync()
            logger.info(f"✅ Synkronoitu {len(synced)} komentoa globaalisti!")
        except Exception as e:
            logger.error(f"❌ Synkronointivirhe: {e}")
            
        await self.change_presence(activity=discord.Game(name="Hallitsen palvelinta 🛠️"))

# --- KÄYNNISTYSLOGIIKKA ---
async def start_bot():
    # Etsii tokenia useammalla mahdollisella nimellä
    token = os.getenv("TOKEN") or os.getenv("DISCORD_TOKEN")
    
    if not token:
        logger.error("❌ TOKEN puuttuu! Varmista .env tiedostoon rivi: TOKEN=sinun_token")
        return

    bot = TerasBot()
    
    async with bot:
        try:
            await bot.start(token)
        except Exception as e:
            logger.error(f"❌ Virhe käynnistyksessä: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(start_bot())
    except KeyboardInterrupt:
        logger.info("👋 Botti sammutettu.")

