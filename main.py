import discord
from discord.ext import commands
import os
import asyncio
import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from google import genai

load_dotenv()

class TeräsBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.db = None
        self.config_col = None
        self.ai = None
        self.start_time = datetime.datetime.now()

    async def setup_hook(self):
        # 1. ALUSTETAAN TIETOKANTA
        uri = os.getenv("MONGODB_URI")
        if uri:
            try:
                client = AsyncIOMotorClient(uri)
                self.db = client["terasbot_db"]
                self.config_col = self.db["config"]
                print("✅ MongoDB yhteys alustettu.")
            except Exception as e:
                print(f"❌ MongoDB virhe: {e}")

        # 2. ALUSTETAAN GEMINI AI (v1)
        ai_key = os.getenv("GEMINI_API_KEY")
        if ai_key:
            try:
                self.ai = genai.Client(api_key=ai_key, http_options={'api_version': 'v1'})
                print("✅ Gemini AI alustettu (v1).")
            except Exception as e:
                print(f"❌ AI-virhe: {e}")

        # 3. LADATAAN MODUULIT VASTA NYT
        if os.path.exists("./cogs"):
            for filename in os.listdir("./cogs"):
                if filename.endswith(".py"):
                    try:
                        await self.load_extension(f"cogs.{filename[:-3]}")
                        print(f"📦 Ladattu: {filename}")
                    except Exception as e:
                        print(f"⚠️ Virhe moduulissa {filename}: {e}")
        
        await self.tree.sync()

    async def on_ready(self):
        print("---")
        print(f"🚀 {self.user} livenä!")
        print(f"⏰ Käynnistyi: {self.start_time.strftime('%H:%M:%S')}")
        print("---")
        
        # Pieni viive varmistamaan rajapintojen vakaus
        await asyncio.sleep(3)
        await self.generoi_hype()

    async def generoi_hype(self):
        if not self.ai: return
        try:
            # Kokeillaan ensisijaista nimeä
            response = await asyncio.to_thread(
                self.ai.models.generate_content,
                model="gemini-1.5-flash",
                contents="Kirjoita lyhyt, energinen suomenkielinen tervehdys botin käynnistymisen kunniaksi."
            )
            print(f"✨ Hype: {response.text.strip()}")
        except Exception as e:
            print(f"⚠️ Hype epäonnistui (gemini-1.5-flash): {e}")
            # Vararatkaisu jos 404 jatkuu
            try:
                response = await asyncio.to_thread(
                    self.ai.models.generate_content,
                    model="gemini-1.5-flash-latest",
                    contents="Bot on päällä. Sano jotain siistiä."
                )
                print(f"✨ Hype (latest): {response.text.strip()}")
            except:
                print("❌ Kaikki AI-hype-yritykset epäonnistuivat.")

if __name__ == "__main__":
    bot = TeräsBot()
    bot.run(os.getenv("DISCORD_TOKEN"))
