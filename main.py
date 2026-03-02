import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import logging

# Ladataan ympäristömuuttujat
load_dotenv()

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

    async def setup_hook(self):
        """Suoritetaan kerran botin käynnistyessä."""
        
        # 1. TIETOKANTAYHTEYS
        self.db_client = AsyncIOMotorClient(os.getenv("MONGODB_URI"))
        self.db = self.db_client["terasbot_db"]
        self.config_col = self.db["config"]
        
        logger.info("🗄️ Tietokantayhteys muodostettu.")

        # 2. DYNAAMINEN MODUULIEN LATAUS ALIKANSIOSTA
        # Oletetaan, että kansion nimi on 'cogs'
        kansio = "cogs" 
        
        for filename in os.listdir(f'./{kansio}'):
            if filename.endswith('.py') and not filename.startswith('__'):
                try:
                    # Muunnetaan tiedostonimi muotoon 'cogs.admin'
                    await self.load_extension(f"{kansio}.{filename[:-3]}")
                    logger.info(f"✅ Moduuli ladattu: {kansio}.{filename[:-3]}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        logger.info(f"🚀 Botti on online: {self.user.name}")
        await self.change_presence(activity=discord.Game(name="Hallitsen palvelinta 🛠️"))

# --- KÄYNNISTYS ---
async def main():
    bot = TerasBot()
    async with bot:
        await bot.start(os.getenv("DISCORD_TOKEN"))

if __name__ == "__main__":
    asyncio.run(main())
