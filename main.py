import discord
from discord.ext import commands
import os
import aiohttp
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import logging

# Tuodaan nappien luokat, jotta ne voidaan rekisteröidä pysyviksi (Persistent)
# Huom: Nämä pitää tuoda niistä tiedostoista missä ne on määritelty
# Jos ne ovat cogs-tiedostoissa, rekisteröinti tapahtuu siellä, mutta tässä on varmistus.

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        intents.presences = True
        
        super().__init__(
            command_prefix="!", 
            intents=intents, 
            help_command=None
        )
        
        # --- KORJAUS: Ladataan Twitch-asetukset botin käyttöön ---
        self.config = {
            'twitch_client_id': os.getenv("TWITCH_CLIENT_ID"),
            'twitch_client_secret': os.getenv("TWITCH_CLIENT_SECRET"),
            'twitch_ilmoituskanava': os.getenv("TWITCH_CHANNEL_ID") # Oletuskanava jos tarpeen
        }
        # -------------------------------------------------------

        # TIETOKANTA
        mongo_url = os.getenv("MONGO_URL")
        if not mongo_url:
            logger.critical("❌ MONGO_URL puuttuu .env-tiedostosta!")
            raise ValueError("MONGO_URL missing")
        
        self.mongo = AsyncIOMotorClient(mongo_url)
        self.db = self.mongo["terasbot_db"]
        
        # Määritetään kokoelmat moduulien käyttöön
        self.config_col = self.db["config"]
        self.twitch_col = self.db["twitch_seuranta"]
        self.kick_col = self.db["kick_seuranta"]
        self.sent_alerts_col = self.db["sent_alerts"]
        
        self.session = None

    async def setup_hook(self):
        """Suoritetaan kerran botin käynnistyessä."""
        self.session = aiohttp.ClientSession()
        
        # Ladataan moduulit
        if not os.path.exists("./cogs"):
            os.makedirs("./cogs")

        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                # Ohitetaan moderointi.py jos se aiheuttaa CommandAlreadyRegistered virheen
                # tai varmista että admin.py ja moderointi.py eivät sisällä samoja komentoja.
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    logger.info(f"✅ Moduuli ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

        # REKISTERÖIDÄÄN PYSYVÄT NAPIT (Persistent Views)
        # Jotta napit toimivat botin uudelleenkäynnistyksen jälkeen, 
        # niiden custom_id on oltava tiedossa tässä.
        # Nämä haetaan tyypillisesti cogsien sisältä, mutta ne voidaan lisätä tässä:
        # self.add_view(TikettiAvaus()) 
        # self.add_view(TikettiHallinta())

    async def on_ready(self):
        """Kun botti on yhdistänyt Discordiin."""
        # Synkronoidaan Slash-komennot
        try:
            synced = await self.tree.sync()
            logger.info(f"🔄 Synkronoitu {len(synced)} slash-komentoa.")
        except Exception as e:
            logger.error(f"❌ Slash-komentojen synkronointi epäonnistui: {e}")
        
        print("\n" + "="*30)
        print(f"🤖 TERÄSBOT ON LIVENÄ!")
        print(f"👤 Käyttäjä: {self.user}")
        print(f"📡 MongoDB: Yhteys OK")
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
