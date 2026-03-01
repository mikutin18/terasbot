import discord
from discord.ext import commands
import os
import aiohttp
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        intents.presences = True
        
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        # TIETOKANTA - Varmista että .env:ssä on oikea MONGO_URI!
        self.mongo = AsyncIOMotorClient(os.getenv("MONGO_URI"))
        self.db = self.mongo["terasbot_db"]
        
        # Kaikki tarvittavat kokoelmat (Collections)
        self.config_col = self.db["config"]
        self.twitch_col = self.db["twitch_seuranta"]
        self.kick_col = self.db["kick_seuranta"]
        self.sent_alerts_col = self.db["sent_alerts"]
        
        self.session = None

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    print(f"✅ Ladattu: {filename}")
                except Exception as e:
                    print(f"❌ Virhe {filename}: {e}")

    async def on_ready(self):
        await self.tree.sync()
        print(f"--- {self.user} ON VALMIS ---")

if __name__ == "__main__":
    bot = TerasBot()
    bot.run(os.getenv("DISCORD_TOKEN"))
