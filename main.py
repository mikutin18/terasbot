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
        self.ai_malli = "gemini-1.5-flash" # Oletus, jos listaus epäonnistuu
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

        # 2. Gemini AI (SDK v1 tyyliin)
        ai_key = os.getenv("GEMINI_API_KEY")
        if ai_key:
            try:
                # Käytetään v1betaa, koska se on joustavin
                self.ai = genai.Client(api_key=ai_key, http_options={'api_version': 'v1beta'})
                print("✅ Gemini AI alustettu (v1beta).")
                
                # Dynaaminen mallin haku (Korjattu SDK v1 syntaksi)
                print("🔍 Etsitään käytettävissä olevia malleja...")
                available_models = []
                # Uudessa SDK:ssa models.list() palauttaa listan objekteja, joilla on 'name' ja 'supported_actions'
                for m in self.ai.models.list():
                    # Tarkistetaan tuki sisällön generoinnille
                    if 'generateContent' in m.supported_actions or 'generate_content' in m.supported_actions:
                        available_models.append(m.name)
                
                if available_models:
                    # Etsitään mieluiten flash-malli
                    flash = [m for m in available_models if "flash" in m.lower()]
                    # Tallennetaan nimi (esim. 'gemini-1.5-flash' tai 'models/gemini-1.5-flash')
                    self.ai_malli = flash[0] if flash else available_models[0]
                    print(f"🎯 Valittu AI-malli: {self.ai_malli}")
                else:
                    print("⚠️ Ei löytynyt sopivia malleja, käytetään oletusta.")
                    
            except Exception as e:
                print(f"❌ AI-alustusvirhe listauksessa: {e}")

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

    async def on_ready(self):
        print("---")
        print(f"🚀 {self.user} livenä!")
        print("---")
        await asyncio.sleep(5)
        await self.generoi_hype()

    async def generoi_hype(self):
        if self.ai is None: return
        try:
            # Käytetään dynaamisesti löytynyttä nimeä
            response = await asyncio.to_thread(
                self.ai.models.generate_content,
                model=self.ai_malli,
                contents="Kirjoita lyhyt suomenkielinen hype-tervehdys botin käynnistymisestä."
            )
            if response and response.text:
                print(f"✨ Hype: {response.text.strip()}")
        except Exception as e:
            print(f"❌ Hype-virhe ({self.ai_malli}): {e}")

if __name__ == "__main__":
    bot = TeräsBot()
    bot.run(os.getenv("DISCORD_TOKEN"))
