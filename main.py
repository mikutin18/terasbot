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
        
        # Twitch-moduulin vaatima config-sanakirja
        self.config = {
            'twitch_client_id': os.getenv("TWITCH_CLIENT_ID"),
            'twitch_client_secret': os.getenv("TWITCH_CLIENT_SECRET")
        }

    async def setup_hook(self):
        """Suoritetaan botin käynnistyessä: Tietokanta ja Moduulien lataus."""
        
        # --- TIETOKANTAYHTEYS ---
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        if not mongo_uri:
            logger.critical("❌ MONGO_URL puuttuu!")
            return

        try:
            self.db_client = AsyncIOMotorClient(mongo_uri)
            await self.db_client.admin.command('ping')
            self.db = self.db_client["terasbot_db"]
            
            # KORJAUS: Määritetään config_col, jota kick.py ja muut moduulit tarvitsevat
            self.config_col = self.db["config"] 
            
            logger.info("🗄️ Tietokantayhteys muodostettu ja config_col määritetty.")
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
        """Kun botti on online ja synkronointi suoritetaan."""
        try:
            # Listataan komennot terminaaliin varmistusta varten
            all_cmds = [cmd.name for cmd in self.tree.get_commands()]
            logger.info(f"🔍 Löydetyt komennot ({len(all_cmds)} kpl): {', '.join(all_cmds)}")
            
            synced = await self.tree.sync()
            logger.info(f"✅ Synkronoitu {len(synced)} slash-komentoa globaalisti.")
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
        logger.info("👋 Sammutettu.")
