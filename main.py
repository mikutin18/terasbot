import discord
from discord.ext import commands
import motor.motor_asyncio
import os
import asyncio
import datetime
from dotenv import load_dotenv

load_dotenv()

try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True 
        
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        self.start_time = datetime.datetime.now(datetime.timezone.utc)
        self.ai_malli = "Gemini 2.0 Flash"
        
        # Tietokanta-alustus
        mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI") or "mongodb://127.0.0.1:27017"
        self.mongo_client = motor.motor_asyncio.AsyncIOMotorClient(mongo_uri, serverSelectionTimeoutMS=5000)
        self.db = self.mongo_client["terasbot_db"]
        self.config_col = self.db["config"]

        # AI-alustus
        self.ai = None
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key and HAS_GENAI:
            self.ai = genai.Client(api_key=api_key)

    async def setup_hook(self):
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                await self.load_extension(f'cogs.{filename[:-3]}')
        await self.tree.sync()

    async def on_ready(self):
        print(f"--- {self.user} ON LINJOILLA ---")
        if not hasattr(self, 'owner_id') or self.owner_id is None:
            app_info = await self.application_info()
            self.owner_id = app_info.owner.id
        await self.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name="Render Pro | /ohje"))

async def main():
    bot = TerasBot()
    async with bot:
        await bot.start(os.getenv("DISCORD_TOKEN"))

if __name__ == "__main__":
    asyncio.run(main())
