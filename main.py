import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        self.db = None
        self.config_col = None
        self.ai_key = os.getenv("GEMINI_API_KEY") # Tallennetaan vain avain

    async def setup_hook(self):
        # MongoDB
        self.mongo_client = AsyncIOMotorClient(os.getenv("MONGODB_URI"))
        self.db = self.mongo_client["terasbot_db"]
        self.config_col = self.db["config"]
        
        # Ladataan cogit
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                await self.load_extension(f"cogs.{filename[:-3]}")
        
        await self.tree.sync()
        print("✅ Botti valmis ja rajapinta ohitettu suoralla kutsulla!")

async def main():
    bot = TerasBot()
    async with bot:
        await bot.start(os.getenv("DISCORD_TOKEN"))

if __name__ == "__main__":
    asyncio.run(main())
