import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import logging
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        # Määritetään tarvittavat oikeudet (Intents)
        intents = discord.Intents.default()
        intents.members = True          # Roolien ja jäsenten hallinta
        intents.message_content = True  # Viestien lukeminen (AI ja komennot)
        intents.presences = True        # TÄRKEÄ: Mahdollistaa striimaus-statuksen havaitsemisen

        super().__init__(
            command_prefix="!", 
            intents=intents, 
            help_command=None
        )

    async def setup_hook(self):
        # Tietokantayhteyden alustus
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        if not mongo_uri:
            logger.error("❌ MONGO_URL puuttuu ympäristömuuttujista!")
            return

        self.db_client = AsyncIOMotorClient(mongo_uri)
        self.db = self.db_client["terasbot_db"]
        self.config_col = self.db["config"]

        # Ladataan kaikki moduulit cogs-kansiosta
        if not os.path.exists('./cogs'):
            os.makedirs('./cogs')
            logger.info("📁 Luotu puuttuva cogs-kansio.")

        for filename in os.listdir('./cogs'):
            if filename.endswith('.py') and not filename.startswith('__'):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    logger.info(f"✅ Moduuli ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        # Asetetaan botin tila
        await self.change_presence(
            activity=discord.Game(name="/ohje | TeräsBot 2026")
        )
        
        # Synkronoidaan Slash-komennot Discordin kanssa
        print("🔄 Synkronoidaan slash-komentoja...")
        try:
            # Synkronoi kaikki globaalit komennot
            synced = await self.tree.sync()
            logger.info(f"✅ Synkronoitu {len(synced)} Slash-komentoa.")
        except Exception as e:
            logger.error(f"❌ Synkronointivirhe: {e}")
            
        print(f"🤖 {self.user} ON LIVENÄ JA VALMIINA!")

async def main():
    # Varmistetaan että TOKEN löytyy
    token = os.getenv("TOKEN")
    if not token:
        logger.error("❌ Botin TOKEN puuttuu!")
        return

    bot = TerasBot()
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Botti sammutettu manuaalisesti.")
