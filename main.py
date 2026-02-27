import os
import discord
from discord.ext import commands
import aiohttp
from aiohttp import web
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# --- LOKITUS ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

load_dotenv()

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
MONGO_URL = os.getenv("MONGO_URL")
PORT = int(os.getenv("PORT", 8080))

class TerasBot(commands.AutoShardedBot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.session = None
        self.db_client = None

    async def setup_hook(self):
        # Yhdistetään tietokantaan ja API-sessioon
        if self.session is None: self.session = aiohttp.ClientSession()
        if self.db_client is None: self.db_client = AsyncIOMotorClient(MONGO_URL)
        
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        # Ladataan kaikki Cogsit (rattaat) cogs-kansiosta
        if os.path.exists('./cogs'):
            for filename in os.listdir('./cogs'):
                if filename.endswith('.py'):
                    try:
                        await self.load_extension(f'cogs.{filename[:-3]}')
                        logger.info(f"⚙️ Ladattu ratas: {filename}")
                    except Exception as e:
                        logger.error(f"❌ Virhe ladattaessa {filename}: {e}")

        # Synkronoidaan slash-komennot
        logger.info("Synkronoidaan Slash-komennot...")
        await self.tree.sync()
        logger.info("Slash-komennot synkronoitu!")

        # Railwayn vaatima web-palvelin
        app = web.Application()
        app.add_routes([web.get('/', lambda r: web.json_response({"status": "online"}))])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', PORT).start()

    async def on_guild_remove(self, guild):
        """Siivoaa tietokannan automaattisesti, kun botti poistetaan palvelimelta"""
        logger.info(f"Poistuttiin palvelimelta: {guild.name} ({guild.id}). Siivotaan tiedot...")
        if self.db_client:
            await self.config_col.delete_one({"guild_id": guild.id})
            await self.twitch_col.delete_many({"guild_id": guild.id})
            await self.kick_col.delete_many({"guild_id": guild.id})
            await self.sent_alerts_col.delete_many({"stream_key": {"$regex": f"^{guild.id}-"}})

bot = TerasBot()

if __name__ == "__main__":
    if not DISCORD_TOKEN:
        logger.error("❌ DISCORD_TOKEN PUUTTUU")
    else:
        bot.run(DISCORD_TOKEN)