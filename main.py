import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import logging

# Konfiguroidaan lokitus konsoliin
load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        # TÄRKEÄÄ: Aktivoidaan kaikki tarvittavat oikeudet (Intents)
        intents = discord.Intents.default()
        intents.members = True          # Sallii jäsenlokit (liittyminen/poistuminen)
        intents.message_content = True  # Sallii viestien lukemisen lokitusta varten
        intents.presences = True        # Hyödyllinen striimitilojen seurantaan

        super().__init__(
            command_prefix="!", 
            intents=intents, 
            help_command=None
        )
        
        # Twitch-apitiedot talteen
        self.config = {
            'twitch_client_id': os.getenv("TWITCH_CLIENT_ID"),
            'twitch_client_secret': os.getenv("TWITCH_CLIENT_SECRET")
        }

    async def setup_hook(self):
        """Suoritetaan ennen botin käynnistystä."""
        # Tietokantayhteys
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        self.db_client = AsyncIOMotorClient(mongo_uri)
        self.db = self.db_client["terasbot_db"]
        
        # Määritetään config_col, jota admin.py ja lokit.py käyttävät
        self.config_col = self.db["config"] 

        # Ladataan kaikki moduulit cogs-kansioista
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py') and not filename.startswith('__'):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    logger.info(f"✅ Moduuli ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        """Suoritetaan kun botti on yhdistänyt Discordiin."""
        # Synkronoidaan slash-komennot globaalisti
        try:
            synced = await self.tree.sync()
            logger.info(f"✅ Synkronoitu {len(synced)} slash-komentoa globaalisti.")
        except Exception as e:
            logger.error(f"❌ Synkronointivirhe: {e}")

        print("\n==============================")
        print(f"🤖 TERÄSBOT ON LIVENÄ!")
        print(f"👤 Käyttäjä: {self.user}")
        print(f"📡 MongoDB: Yhteys OK")
        print("==============================\n")
        
        # Asetetaan botin tila
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching, 
                name="34 komentoa | /ohje"
            )
        )

async def main():
    bot = TerasBot()
    async with bot:
        token = os.getenv("TOKEN")
        if not token:
            logger.error("❌ DISCORD TOKEN PUUTTUU .ENV TIEDOSTOSTA!")
            return
        await bot.start(token)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Botti sammutettu manuaalisesti.")
