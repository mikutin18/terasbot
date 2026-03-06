import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import logging
from dotenv import load_dotenv

# Ladataan ympäristömuuttujat .env-tiedostosta
load_dotenv()

# Lokitusasetukset
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        # Määritetään tarvittavat oikeudet (Intents)
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        
        # Alustetaan botti ilman oletusarvoista help-komentoa (käytämme omaa /ohje-komentoa)
        super().__init__(
            command_prefix="!", 
            intents=intents, 
            help_command=None
        )

    async def setup_hook(self):
        """Suoritetaan kerran botin käynnistyessä ennen yhteyden muodostamista."""
        
        # 1. TIETOKANTA-YHTEYS
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        if mongo_uri:
            try:
                self.db_client = AsyncIOMotorClient(mongo_uri)
                self.db = self.db_client["terasbot_db"]
                self.config_col = self.db["config"]
                logger.info("✅ MongoDB-yhteys muodostettu.")
            except Exception as e:
                logger.error(f"❌ MongoDB-virhe: {e}")
        else:
            logger.warning("⚠️ MONGO_URL puuttuu ympäristömuuttujista.")

        # 2. MODUULIEN (COGS) LATAUS
        # Käydään läpi cogs-kansio ja ladataan jokainen .py-tiedosto
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py') and not filename.startswith('__'):
                extension = f"cogs.{filename[:-3]}"
                try:
                    await self.load_extension(extension)
                    logger.info(f"✅ Moduuli ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        """Suoritetaan, kun botti on kirjautunut sisään ja valmis."""
        
        # Asetetaan botin tila (Activity)
        await self.change_presence(
            activity=discord.Game(name="/ohje | TeräsBot 2026")
        )

        # Automaattinen synkronointi käynnistyksessä
        try:
            # Synkronoi kaikki globaalit app-komennot (slash-komennot)
            synced = await self.tree.sync()
            logger.info(f"✅ Synkronoitu {len(synced)} komentoa.")
        except Exception as e:
            logger.error(f"❌ Synkronointivirhe: {e}")

        print("---")
        print(f"🤖 {self.user} ON LIVENÄ!")
        print(f"🆔 ID: {self.user.id}")
        print("---")

async def main():
    # Tarkistetaan botin token
    token = os.getenv("TOKEN")
    if not token:
        logger.error("❌ TOKEN puuttuu .env-tiedostosta!")
        return

    bot = TerasBot()
    
    async with bot:
        try:
            await bot.start(token)
        except discord.LoginFailure:
            logger.error("❌ Virheellinen Discord-token!")
        except Exception as e:
            logger.error(f"❌ Odottamaton virhe käynnistyksessä: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # Suljetaan botti siististi, jos prosessi keskeytetään (CTRL+C)
        print("🔌 Botti sammutetaan...")
