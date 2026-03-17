import discord
from discord.ext import commands
import motor.motor_asyncio
import os
import asyncio
from dotenv import load_dotenv

# HUOM: Uusi kirjastomuoto
try:
    from google import genai
except ImportError:
    print("❌ VIRHE: Kirjastoa 'google-genai' ei löytynyt. Varmista requirements.txt!")
    genai = None

load_dotenv()

class TeräsBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        
        super().__init__(
            command_prefix="!", 
            intents=intents,
            help_command=None
        )
        
        # Tietokanta
        mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
        self.mongo_client = motor.motor_asyncio.AsyncIOMotorClient(mongo_uri)
        self.db = self.mongo_client["terasbot_db"]
        self.config_col = self.db["config"]
        
        # AI Alustus (Uusi versio)
        self.ai = None
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key and genai:
            self.ai = genai.Client(api_key=api_key)
            print("✅ AI alustettu (google-genai)")

    async def setup_hook(self):
        print("--- Ladataan moduulit ---")
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                try:
                    await self.load_extension(f'cogs.{filename[:-3]}')
                    print(f"✅ Ladattu: {filename}")
                except Exception as e:
                    print(f"❌ Virhe moduulissa {filename}: {e}")
        
        await self.tree.sync()

    async def on_ready(self):
        print(f"--- {self.user} on linjoilla! ---")

async def main():
    bot = TeräsBot()
    async with bot:
        token = os.getenv("DISCORD_TOKEN")
        if not token:
            print("❌ DISCORD_TOKEN puuttuu .env tiedostosta!")
            return
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
