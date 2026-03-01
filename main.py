import discord
from discord.ext import commands
import os
import aiohttp
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import logging

# Ladataan ympäristömuuttujat
load_dotenv()

# Lokitus päälle, jotta nähdään mitä tapahtuu
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        intents.presences = True
        
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        # OTETAAN YHTEYS MONGODB-PILVEEN (Kuvasi perusteella MONGO_URL)
        mongo_url = os.getenv("MONGO_URL")
        if not mongo_url:
            logger.error("❌ MONGO_URL puuttuu .env-tiedostosta!")
        
        self.mongo = AsyncIOMotorClient(mongo_url)
        self.db = self.mongo["terasbot_db"]
        
        # Määritetään kokoelmat
        self.config_col = self.db["config"]
        self.twitch_col = self.db["twitch_seuranta"]
        self.kick_col = self.db["kick_seuranta"]
        self.sent_alerts_col = self.db["sent_alerts"]
        
        self.session = None

    async def setup_hook(self):
        # Luodaan HTTP-sessio kerran botin elinkaaren aikana
        self.session = aiohttp.ClientSession()
        
        # Ladataan kaikki moduulit cogs-kansiosta
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    print(f"✅ Ladattu: {filename}")
                except Exception as e:
                    print(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        await self.tree.sync()
        print(f"--- TERÄSBOT ON LIVENÄ ---")
        print(f"Käyttäjä: {self.bot.user}")

if __name__ == "__main__":
    bot = TerasBot()
    bot.run(os.getenv("DISCORD_TOKEN"))
