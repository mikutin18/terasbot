import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from google import genai
from dotenv import load_dotenv

load_dotenv()

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.presences = True

        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None
        )
        
        self.db = None
        self.config_col = None
        self.ai = None
        self.ai_malli = "gemini-1.5-flash" # Pelkkä nimi ilman polkua

    async def setup_hook(self):
        # MongoDB alustus
        try:
            mongo_url = os.getenv("MONGODB_URI")
            if mongo_url:
                self.mongo_client = AsyncIOMotorClient(mongo_url)
                self.db = self.mongo_client["terasbot_db"]
                self.config_col = self.db["config"]
                print("✅ Tietokantayhteys muodostettu (MongoDB)")
        except Exception as e:
            print(f"❌ MongoDB Virhe: {e}")

        # Gemini AI alustus
        try:
            ai_key = os.getenv("GEMINI_API_KEY")
            if ai_key:
                self.ai = genai.Client(api_key=ai_key)
                print(f"✅ Gemini AI alustettu (Malli: {self.ai_malli})")
        except Exception as e:
            print(f"❌ AI Virhe: {e}")

        # Cogien lataus (automaattinen)
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py") and filename != "testi_tervetuloa.py": # Skipataan testi
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    print(f"  - Ladattu: {filename}")
                except Exception as e:
                    print(f"  - ❌ Virhe tiedostossa {filename}: {e}")

        # Synkronointi
        try:
            synced = await self.tree.sync()
            print(f"🌐 {len(synced)} Slash-komentoa synkronoitu.")
        except Exception as e:
            print(f"❌ Synkro-virhe: {e}")

    async def on_ready(self):
        print(f"--- {self.user} ON LINJOILLA ---")
        await self.change_presence(activity=discord.Game(name="TeräsTupaa | /ohje"))

async def main():
    bot = TerasBot()
    async with bot:
        await bot.start(os.getenv("DISCORD_TOKEN"))

if __name__ == "__main__":
    asyncio.run(main())
