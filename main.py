import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import logging
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        # Määritellään nämä jo tässä, jotta cogsit löytävät ne heti
        self.db = None
        self.config_col = None

    async def setup_hook(self):
        # 1. Yhdistetään tietokantaan
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        self.db_client = AsyncIOMotorClient(mongo_uri)
        self.db = self.db_client["terasbot_db"]
        
        # TÄMÄ PUUTTUI: Määritellään striimi- ja asetuskokoelmat
        self.config_col = self.db["server_configs"]
        
        # 2. LADATAAN COGSIT
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py') and not filename.startswith('__'):
                try:
                    # Tärkeää: ladataan tiedostot vasta kun DB on valmis
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    logger.info(f"✅ Ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        await self.change_presence(activity=discord.Game(name="/ohje | 2026"))
        print(f"🤖 {self.user} ON LIVENÄ!")
        
        # PAKOTETTU SYNKRONOINTI
        try:
            synced = await self.tree.sync()
            print(f"🔄 Synkronoitu {len(synced)} komentoa Discordiin!")
        except Exception as e:
            print(f"❌ Synkronointivirhe: {e}")

async def main():
    token = os.getenv("TOKEN")
    if not token:
        print("❌ Virhe: TOKEN puuttuu .env tiedostosta tai ympäristömuuttujista!")
        return
        
    bot = TerasBot()
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
