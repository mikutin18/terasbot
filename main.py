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
        self.db = None
        self.config_col = None

    async def setup_hook(self):
        # Tietokantayhteys
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        self.db_client = AsyncIOMotorClient(mongo_uri)
        self.db = self.db_client["terasbot_db"]
        self.config_col = self.db["server_configs"]
        
        # Ladataan moduulit
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py') and not filename.startswith('__'):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    logger.info(f"✅ Ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        await self.change_presence(activity=discord.Game(name="/ohje | 2026"))
        print(f"🤖 {self.user} ON LIVENÄ!")
        
        # SIIVOUS JA SYNKRONOINTI
        try:
            # 1. Vaihda tähän oma palvelimesi ID poistaaksesi tuplat
            guild_id = 1022550705619337256 # ⚠️ MUUTA TÄMÄ
            guild = discord.Object(id=guild_id)
            
            # Poistetaan ne ärsyttävät tuplat
            self.tree.clear_commands(guild=guild)
            await self.tree.sync(guild=guild)
            
            # Rekisteröidään kaikki virallisesti (sis. /ping, /statsit jne.)
            synced = await self.tree.sync()
            print(f"🔄 Synkronoitu globaalisti: {len(synced)} komentoa.")
        except Exception as e:
            print(f"❌ Synkkausvirhe: {e}")

async def main():
    token = os.getenv("TOKEN")
    bot = TerasBot()
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
