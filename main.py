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
        # Oletus, joka on varmasti olemassa v1beta-versiossa
        self.ai_malli = "gemini-1.5-flash" 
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
                # Alustetaan v1beta
                self.ai = genai.Client(api_key=ai_key, http_options={'api_version': 'v1beta'})
                print("✅ Gemini AI alustettu (v1beta).")
                
                print("🔍 Etsitään käytettävissä olevia malleja...")
                available_models = []
                for m in self.ai.models.list():
                    # Tarkistetaan tuki molemmilla mahdollisilla nimityksillä
                    actions = m.supported_actions if hasattr(m, 'supported_actions') else []
                    if 'generateContent' in actions or 'generate_content' in actions:
                        # Tallennetaan nimi sellaisenaan kuin SDK sen antaa
                        available_models.append(m.name)
                
                if available_models:
                    # Suositaan uusimpia malleja (esim. 2.5 tai 1.5 flash)
                    flash_models = [m for m in available_models if "flash" in m.lower()]
                    # Puhdistetaan nimi (varmistetaan ettei tule tupla-models/ etuliitettä)
                    raw_model = flash_models[0] if flash_models else available_models[0]
                    self.ai_malli = raw_model
                    print(f"🎯 Valittu AI-malli: {self.ai_malli}")
                else:
                    print("⚠️ Ei löytynyt sopivia malleja, käytetään oletusta.")
                    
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

    async def on_ready(self):
        print("---")
        print(f"🚀 {self.user} livenä!")
        print("---")
        # Pieni viive, jotta kaikki modulit ehtivät mukaan
        await asyncio.sleep(2)
        await self.generoi_hype()

    async def generoi_hype(self):
        if not self.ai: return
        try:
            # Käytetään dynaamisesti valittua mallia
            # Huom: genai SDK v1 käyttää mallin nimeä sellaisenaan
            response = await asyncio.to_thread(
                self.ai.models.generate_content,
                model=self.ai_malli,
                contents="Kirjoita YKSI lyhyt, energinen suomenkielinen hype-lause botin käynnistymisestä. Ei listoja, vain lause."
            )
            if response and response.text:
                print(f"✨ Hype: {response.text.strip()}")
        except Exception as e:
            # Jos dynaaminen malli pettää, yritetään pakotetulla nimellä
            if "404" in str(e):
                try:
                    # Varajärjestelmä: kokeillaan ilman mahdollista 'models/' etuliitettä
                    puhdas_malli = self.ai_malli.replace("models/", "")
                    response = await asyncio.to_thread(
                        self.ai.models.generate_content,
                        model=puhdas_malli,
                        contents="Botti on livenä!"
                    )
                    print(f"✨ Hype (fallback): {response.text.strip()}")
                except:
                    print(f"❌ Hype-virhe: Mallia {self.ai_malli} ei löytynyt.")
            else:
                print(f"❌ Hype-virhe: {e}")

if __name__ == "__main__":
    bot = TeräsBot()
    bot.run(os.getenv("DISCORD_TOKEN"))
