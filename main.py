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

    async def setup_hook(self):
        # Tietokanta
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        self.db_client = AsyncIOMotorClient(mongo_uri)
        self.db = self.db_client["terasbot_db"]
        self.config_col = self.db["config"]

        # Lataa moduulit cogs-kansiosta
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py') and not filename.startswith('__'):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    logger.info(f"✅ Moduuli ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        # Synkronointi käynnistyksessä
        try:
            synced = await self.tree.sync()
            logger.info(f"✅ Synkronoitu {len(synced)} komentoa.")
        except Exception as e:
            logger.error(f"❌ Synkronointivirhe: {e}")
        print(f"🤖 {self.user} ON LIVENÄ!")

async def main():
    bot = TerasBot()
    async with bot:
        await bot.start(os.getenv("TOKEN"))

if __name__ == "__main__":
    asyncio.run(main())
