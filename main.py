import discord
from discord.ext import commands
import os
import aiohttp
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import logging

# Ladataan ympäristömuuttujat .env-tiedostosta
load_dotenv()

# Lokitus asetukset
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        # Määritetään Intentsit (varmista, että nämä on päällä Discord Developer Portalissa!)
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        intents.presences = True
        
        super().__init__(
            command_prefix="!", 
            intents=intents, 
            help_command=None
        )
        
        # OTETAAN YHTEYS MONGODB-PILVEEN
        mongo_url = os.getenv("MONGO_URL")
        if not mongo_url:
            logger.critical("❌ MONGO_URL puuttuu .env-tiedostosta! Botti ei voi toimia ilman tietokantaa.")
            raise ValueError("MONGO_URL missing")
        
        self.mongo = AsyncIOMotorClient(mongo_url)
        self.db = self.mongo["terasbot_db"]
        
        # Määritetään kokoelmat (Collections)
        self.config_col = self.db["config"]
        self.twitch_col = self.db["twitch_seuranta"]
        self.kick_col = self.db["kick_seuranta"]
        self.sent_alerts_col = self.db["sent_alerts"]
        
        self.session = None

    async def setup_hook(self):
        """Suoritetaan kerran botin käynnistyessä."""
        # Luodaan jaettu HTTP-sessio kaikille moduuleille
        self.session = aiohttp.ClientSession()
        
        # Varmistetaan että cogs-kansio on olemassa
        if not os.path.exists("./cogs"):
            os.makedirs("./cogs")
            logger.warning("Kansiota './cogs' ei löytynyt. Luotiin uusi tyhjä kansio.")

        # Ladataan kaikki moduulit cogs-kansiosta
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    logger.info(f"✅ Moduuli ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        """Kun botti on yhdistänyt Discordiin."""
        # Synkronoidaan Slash-komennot (app_commands)
        await self.tree.sync()
        
        print("\n" + "="*30)
        print(f"🤖 TERÄSBOT ON LIVENÄ!")
        print(f"👤 Käyttäjä: {self.user}")
        print(f"🆔 ID: {self.user.id}")
        print(f"📡 MongoDB: Yhteys muodostettu")
        print("="*30 + "\n")

    async def close(self):
        """Sammutetaan botti siististi."""
        if self.session:
            await self.session.close()
        await super().close()

if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        logger.critical("❌ DISCORD_TOKEN puuttuu .env-tiedostosta!")
    else:
        bot = TerasBot()
        bot.run(token)
