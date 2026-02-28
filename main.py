import os
import discord
from discord.ext import commands
import aiohttp
from aiohttp import web
import logging
import json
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
        if self.session is None: self.session = aiohttp.ClientSession()
        if self.db_client is None: self.db_client = AsyncIOMotorClient(MONGO_URL)
        
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        if os.path.exists('./cogs'):
            for filename in os.listdir('./cogs'):
                if filename.endswith('.py'):
                    try:
                        await self.load_extension(f'cogs.{filename[:-3]}')
                        logger.info(f"⚙️ Ladattu ratas: {filename}")
                    except Exception as e:
                        logger.error(f"❌ Virhe ladattaessa {filename}: {e}")

        logger.info("Synkronoidaan Slash-komennot...")
        await self.tree.sync()
        logger.info("Slash-komennot synkronoitu!")

        # --- TWITCH WEBHOOK VASTAANOTIN ---
        app = web.Application()
        app.add_routes([
            web.get('/', lambda r: web.json_response({"status": "online"})),
            web.post('/callback', self.twitch_webhook) # Tähän Twitch lähettää tiedon
        ])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', PORT).start()
        logger.info(f"🌐 Web-palvelin käynnissä portissa {PORT}")

    async def twitch_webhook(self, request):
        """Käsittelee Twitchin lähettämät Live ja Offline tapahtumat."""
        data = await request.json()
        
        # Twitchin EventSub vaatii välillä haastevastausta (challenge)
        if "challenge" in data:
            return web.Response(text=data["challenge"])

        event = data.get("event", {})
        subscription = data.get("subscription", {})
        sub_type = subscription.get("type")
        user_id = event.get("broadcaster_user_id")

        twitch_cog = self.get_cog("Twitch")
        if not twitch_cog:
            return web.Response(status=500)

        # 1. Striimi alkaa
        if sub_type == "stream.online":
            logger.info(f"📺 Twitch: {event.get('broadcaster_user_name')} on livenä!")
            # Tähän kohtaan lisätään haku tietokannasta ja ilmoituksen lähetys
            # (Tämä vaatii hieman lisää koodia twitch_col haun osalta)
            pass

        # 2. Striimi loppuu -> POISTETAAN VIESTI
        elif sub_type == "stream.offline":
            logger.info(f"🌑 Twitch: {user_id} lopetti striimin. Poistetaan ilmoitus...")
            await twitch_cog.remove_offline_notification(user_id)

        return web.Response(status=200)

    async def on_guild_remove(self, guild):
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
        bot.run(DISCORD_TOKEN)import os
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
