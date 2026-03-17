import discord
from discord.ext import commands
import motor.motor_asyncio
import os
import asyncio
import sys
from dotenv import load_dotenv

# 1. Ladataan ympäristömuuttujat
load_dotenv()

# 2. Tarkistetaan AI-kirjasto (uusi google-genai)
try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False
    print("⚠️ VAROITUS: 'google-genai' kirjastoa ei löydy. Asenna se: pip install google-genai")

class TerasBot(commands.Bot):
    def __init__(self):
        # Määritetään oikeudet (Intents)
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True 
        
        super().__init__(
            command_prefix="!", 
            intents=intents,
            help_command=None
        )
        
        # 3. Tietokanta-alustus (ERITTÄIN VARMA TAPA)
        # Kokeillaan Railwayn oletusnimeä, sitten yleistä nimeä
        mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")
        
        if mongo_uri:
            # Tarkistetaan onko kyseessä pilviyhteys vai paikallinen
            if "mongodb+srv://" in mongo_uri:
                print("🌐 MongoDB: Käytetään pilvitietokantaa (Atlas).")
            else:
                print("🏠 MongoDB: Käytetään paikallista/suoraa osoitetta.")
        else:
            # Jos kumpaakaan ei löydy, käytetään localhostia
            mongo_uri = "mongodb://127.0.0.1:27017"
            print("ℹ️ MongoDB: Ympäristömuuttujaa ei löytynyt. Käytetään oletusta 127.0.0.1.")

        try:
            self.mongo_client = motor.motor_asyncio.AsyncIOMotorClient(
                mongo_uri, 
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=10000
            )
            self.db = self.mongo_client["terasbot_db"]
            self.config_col = self.db["config"]
            print("📡 MongoDB: Yhteysalustus valmis.")
        except Exception as e:
            print(f"❌ MongoDB: Kriittinen virhe alustuksessa: {e}")

        # 4. AI-alustus (Google Gemini)
        self.ai = None
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key and HAS_GENAI:
            try:
                self.ai = genai.Client(api_key=api_key)
                print("✅ AI: Gemini Client valmiina.")
            except Exception as e:
                print(f"❌ AI: Virhe käynnistyksessä: {e}")
        else:
            print("❌ AI: Avain puuttuu tai kirjastoa ei ole asennettu.")

    async def setup_hook(self):
        """Ladataan kaikki moduulit cogs-kansiosta."""
        print("\n--- Ladataan moduulit ---")
        
        if not os.path.exists('./cogs'):
            os.makedirs('./cogs')

        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                try:
                    await self.load_extension(f'cogs.{filename[:-3]}')
                    print(f"✅ Ladattu: {filename}")
                except Exception as e:
                    print(f"❌ Virhe tiedostossa {filename}: {e}")
        
        # Slash-komentojen synkronointi
        try:
            print("--- Synkronoidaan komennot ---")
            synced = await self.tree.sync()
            print(f"✅ {len(synced)} Slash-komentoa synkronoitu.")
        except Exception as e:
            print(f"❌ Synkronointivirhe: {e}")

    async def on_ready(self):
        print(f"\n--- {self.user} ON LINJOILLA ---")
        print(f"ID: {self.user.id}")
        print(f"Palvelimet: {len(self.guilds)}")
        print("----------------------------\n")
        
        # Testataan tietokantayhteys heti alussa
        try:
            await self.mongo_client.admin.command('ping')
            print("📡 Tietokantayhteys vahvistettu: OK")
        except Exception as e:
            print(f"⚠️ VAROITUS: Tietokantayhteys ei vastaa: {e}")
        
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching, 
                name="Render Pro | /ohje"
            )
        )

# 5. Käynnistysfunktio
async def main():
    token = os.getenv("DISCORD_TOKEN")
    
    if not token or len(token) < 30:
        print("❌ VIRHE: DISCORD_TOKEN on virheellinen tai puuttuu!")
        return

    bot = TerasBot()
    
    async with bot:
        try:
            await bot.start(token)
        except discord.errors.LoginFailure:
            print("❌ VIRHE: Discord hylkäsi tokenin. Tarkista se Developer Portalista.")
        except Exception as e:
            print(f"❌ Odottamaton virhe: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Botti sammutettu.")
