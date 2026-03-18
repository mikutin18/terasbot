import discord
from discord.ext import commands
import os
import asyncio
import datetime
from motor.motor_asyncio import AsyncIOMotorClient
import google.generativeai as palmu # Vaihdettu kirjasto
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
        self.ai_malli = "gemini-1.5-flash" 
        self.start_time = datetime.datetime.now(datetime.timezone.utc)

    async def setup_hook(self):
        # 1. MongoDB
        try:
            mongo_url = os.getenv("MONGODB_URI")
            if mongo_url:
                self.mongo_client = AsyncIOMotorClient(mongo_url)
                self.db = self.mongo_client["terasbot_db"]
                self.config_col = self.db["config"]
                print("✅ MongoDB OK")
        except Exception as e:
            print(f"❌ DB Virhe: {e}")

        # 2. Gemini AI (Vakaa versio)
        try:
            ai_key = os.getenv("GEMINI_API_KEY")
            if ai_key:
                palmu.configure(api_key=ai_key)
                # Tallennetaan malli-olio suoraan
                self.ai = palmu.GenerativeModel(self.ai_malli)
                print(f"✅ Gemini AI valmis (Vakaa: {self.ai_malli})")
        except Exception as e:
            print(f"❌ AI Virhe: {e}")

        # 3. Cogit
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                except Exception as e:
                    print(f"❌ Virhe {filename}: {e}")

        # 4. Synkro
        await self.tree.sync()

async def main():
    bot = TerasBot()
    async with bot:
        await bot.start(os.getenv("DISCORD_TOKEN"))

if __name__ == "__main__":
    asyncio.run(main())
