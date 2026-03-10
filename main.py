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

# --- MÄÄRITÄ TÄHÄN PALVELIMESI ID ---
# (Kopioi se klikkaamalla palvelimen nimeä oikealla ja "Kopioi ID")
TEST_GUILD_ID = 1022550705619337256 # VAIHDA TÄMÄ

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.db = None
        self.config_col = None

    async def setup_hook(self):
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        self.db_client = AsyncIOMotorClient(mongo_uri)
        self.db = self.db_client["terasbot_db"]
        self.config_col = self.db["server_configs"]
        
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py') and not filename.startswith('__'):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    logger.info(f"✅ Ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        await self.change_presence(activity=discord.Game(name="/ohje | 2026"))
        print(f"🤖 {self.user} ON LIVENÄ!")
        
        # --- TÄMÄ PAKOTTAA KOMENNOT HETI NÄKYVIIN ---
        try:
            guild = discord.Object(id=TEST_GUILD_ID)
            # Kopioidaan kaikki globaalit komennot tälle yhdelle palvelimelle
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
            print(f"⚡ PIKASYNRONTI VALMIS: {len(synced)} komentoa näkyy nyt palvelimellasi!")
        except Exception as e:
            print(f"❌ Pikasync epäonnistui: {e}")

async def main():
    token = os.getenv("TOKEN")
    bot = TerasBot()
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
