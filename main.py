import discord
from discord.ext import commands
import os
import aiohttp
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Ladataan ympäristömuuttujat (.env tiedostosta)
load_dotenv()

class TerasBot(commands.Bot):
    def __init__(self):
        # Määritetään tarvittavat oikeudet (Intents)
        intents = discord.Intents.default()
        intents.members = True          # Tarvitaan tervetuloviestiin
        intents.message_content = True  # Tarvitaan komentojen lukemiseen
        intents.presences = True        # Tarvitaan striimitilan seurantaan
        
        super().__init__(
            command_prefix="!", 
            intents=intents,
            help_command=None
        )
        
        # Tietokantayhteys (MongoDB)
        self.mongo = AsyncIOMotorClient(os.getenv("MONGO_URI"))
        self.db = self.mongo["terasbot_db"]
        self.config_col = self.db["config"]
        self.twitch_col = self.db["twitch_seuranta"]
        
        # HTTP-sessio API-hakuja varten
        self.session = None

    async def setup_hook(self):
        """Suoritetaan kerran botin käynnistyessä."""
        self.session = aiohttp.ClientSession()
        
        # 1. Ladataan kaikki moduulit cogs-kansioista automaattisesti
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    print(f"✅ Ladattu moduuli: {filename}")
                except Exception as e:
                    print(f"❌ Virhe ladattaessa {filename}: {e}")

        # 2. Rekisteröidään tervetuloviestin napit (Persistent View)
        # Tuodaan luokka Welcome-moduulista
        from cogs.welcome import RooliValinta
        self.add_view(RooliValinta())

    async def on_ready(self):
        """Botti on linjoilla."""
        # Synkronoidaan Slash-komennot Discordiin
        await self.tree.sync()
        
        print(f"--- TERÄSBOT ON VALMIS ---")
        print(f"Käyttäjä: {self.user}")
        print(f"ID: {self.user.id}")
        print(f"Ping: {round(self.latency * 1000)}ms")
        print("---------------------------")

    async def close(self):
        """Suljetaan sessiot siististi."""
        await super().close()
        if self.session:
            await self.session.close()

# Käynnistetään botti
if __name__ == "__main__":
    bot = TerasBot()
    bot.run(os.getenv("DISCORD_TOKEN"))
