import discord
from discord.ext import commands
import os
import asyncio
import datetime
import google.generativeai as genai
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
        self.ai = None
        self.start_time = datetime.datetime.now(datetime.timezone.utc)

    async def setup_hook(self):
        # 1. MongoDB
        try:
            mongo_uri = os.getenv("MONGODB_URI")
            self.mongo_client = AsyncIOMotorClient(mongo_uri)
            self.db = self.mongo_client["terasbot_db"]
            self.config_col = self.db["config"]
            print("✅ MongoDB OK")
        except Exception as e:
            print(f"❌ DB Virhe: {e}")

        # 2. Gemini AI Alustus (Vakaa versio)
        try:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                genai.configure(api_key=api_key)
                # Pakotetaan malli ilman 'models/' polkua
                # 'gemini-1.5-flash' on vakain nimi tälle kirjastolle
                self.ai = genai.GenerativeModel(model_name='gemini-1.5-flash')
                print("✅ Gemini AI OK (Vakaa versio)")
        except Exception as e:
            print(f"❌ AI Alustusvirhe: {e}")

        # 3. Cogien lataus
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                except Exception as e:
                    print(f"❌ Cog Virhe {filename}: {e}")

        await self.tree.sync()

async def main():
    bot = TerasBot()
    async with bot:
        token = os.getenv("DISCORD_TOKEN")
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
