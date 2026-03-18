import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from google import genai
from dotenv import load_dotenv

# Ladataan ympäristömuuttujat (.env tiedostosta tai Railwaysta)
load_dotenv()

class TerasBot(commands.Bot):
    def __init__(self):
        # Määritetään oikeudet (Intents)
        # HUOM: Varmista että 'Server Members Intent' on päällä Discord Developer Portalissa!
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.presences = True

        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None
        )
        
        # Alustetaan tietokanta ja AI myöhempää käyttöä varten
        self.db = None
        self.config_col = None
        self.ai = None
        self.ai_malli = "models/gemini-2.0-flash" # Voit vaihtaa mallia tästä

    async def setup_hook(self):
        """Suoritetaan botin käynnistyessä ennen yhteyden muodostamista."""
        
        # 1. Yhdistetään MongoDB-tietokantaan
        try:
            mongo_url = os.getenv("MONGODB_URI")
            if mongo_url:
                self.mongo_client = AsyncIOMotorClient(mongo_url)
                self.db = self.mongo_client["terasbot_db"]
                self.config_col = self.db["config"]
                print("✅ Tietokantayhteys muodostettu (MongoDB)")
            else:
                print("⚠️ MONGO_URL puuttuu ympäristömuuttujista!")
        except Exception as e:
            print(f"❌ Virhe tietokantayhteydessä: {e}")

        # 2. Alustetaan Gemini AI
        try:
            ai_key = os.getenv("GEMINI_API_KEY")
            if ai_key:
                self.ai = genai.Client(api_key=ai_key)
                print(f"✅ Gemini AI alustettu (Malli: {self.ai_malli})")
            else:
                print("⚠️ GEMINI_API_KEY puuttuu!")
        except Exception as e:
            print(f"❌ Virhe AI-alustuksessa: {e}")

        # 3. Ladataan kaikki Cog-tiedostot automaattisesti cogs-kansiosta
        print("--- Ladataan laajennukset ---")
        if os.path.exists("./cogs"):
            for filename in os.listdir("./cogs"):
                if filename.endswith(".py"):
                    try:
                        await self.load_extension(f"cogs.{filename[:-3]}")
                        print(f"  - Ladattu: {filename}")
                    except Exception as e:
                        print(f"  - ❌ Virhe tiedostossa {filename}: {e}")
        else:
            print("⚠️ 'cogs' kansiota ei löytynyt!")

        # 4. Synkronoidaan slash-komennot
        print("--- Synkronoidaan komennot ---")
        try:
            synced = await self.tree.sync()
            print(f"🌐 {len(synced)} Slash-komentoa synkronoitu Discordiin.")
        except Exception as e:
            print(f"❌ Virhe synkronoinnissa: {e}")

    async def on_ready(self):
        print("-------------------------------")
        print(f"--- {self.user} ON LINJOILLA ---")
        print(f"ID: {self.user.id}")
        print("-------------------------------")
        
        # Asetetaan botille tila
        await self.change_presence(
            activity=discord.Game(name="TeräsTupaa | /ohje")
        )

# Botin käynnistysfunktio
async def main():
    bot = TerasBot()
    async with bot:
        token = os.getenv("DISCORD_TOKEN")
        if token:
            await bot.start(token)
        else:
            print("❌ DISCORD_TOKEN puuttuu!")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Botti sammutettu manuaalisesti.")
