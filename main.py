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
        self.ai_malli = "" 
        self.start_time = datetime.datetime.now()

    async def setup_hook(self):
        # 1. MongoDB
        uri = os.getenv("MONGODB_URI")
        if uri:
            try:
                client = AsyncIOMotorClient(uri)
                self.db = client["terasbot_db"]
                self.config_col = self.db["config"]
                print("✅ MongoDB yhteys alustettu.")
            except Exception as e:
                print(f"❌ MongoDB virhe: {e}")

        # 2. Gemini AI
        ai_key = os.getenv("GEMINI_API_KEY")
        if ai_key:
            try:
                self.ai = genai.Client(api_key=ai_key, http_options={'api_version': 'v1beta'})
                print("✅ Gemini AI alustettu (v1beta).")
                
                print("🔍 Etsitään käytettävissä olevia malleja...")
                available_models = []
                for m in self.ai.models.list():
                    actions = m.supported_actions if hasattr(m, 'supported_actions') else []
                    if 'generateContent' in actions or 'generate_content' in actions:
                        available_models.append(m.name)
                
                if available_models:
                    flash_models = [m for m in available_models if "flash" in m.lower()]
                    self.ai_malli = flash_models[0] if flash_models else available_models[0]
                    print(f"🎯 Valittu AI-malli: {self.ai_malli}")
                else:
                    self.ai_malli = "gemini-2.5-flash" 
            except Exception as e:
                print(f"❌ AI-alustusvirhe: {e}")

        # 3. Cogs
        if os.path.exists("./cogs"):
            for filename in os.listdir("./cogs"):
                if filename.endswith(".py"):
                    try:
                        await self.load_extension(f"cogs.{filename[:-3]}")
                        print(f"📦 Ladattu: {filename}")
                    except Exception as e:
                        print(f"⚠️ Virhe moduulissa {filename}: {e}")
        
        await self.tree.sync()
        
        # Generoidaan hype tässä, EI on_ready-kohdassa
        if self.ai and self.ai_malli:
            await self.generoi_hype()

    async def on_ready(self):
        # Pidetään on_ready puhtaana vain statustulosteille
        print("---")
        print(f"🚀 {self.user} livenä!")
        print("---")

    async def generoi_hype(self):
        """Generoi napakan hype-viestin."""
        try:
            # Varmistetaan, että käytetään dynaamista nimeä
            response = await asyncio.to_thread(
                self.ai.models.generate_content,
                model=self.ai_malli,
                contents="Kirjoita YKSI lyhyt, energinen suomenkielinen hype-lause botin käynnistymisestä. Älä anna vaihtoehtoja."
            )
            if response and response.text:
                hype_teksti = response.text.strip().replace('"', '')
                print(f"✨ Hype: {hype_teksti}")
        except Exception as e:
            print(f"⚠️ Hype-viestiä ei voitu luoda: {e}")

if __name__ == "__main__":
    bot = TeräsBot()
    bot.run(os.getenv("DISCORD_TOKEN"))
