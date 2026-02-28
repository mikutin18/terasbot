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
TWITCH_CLIENT_ID = os.getenv("TWITCH_ID")  # Railwayn muuttuja
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_SECRET") # Railwayn muuttuja
APP_URL = os.getenv("APP_URL") # Esim. https://terasbot.up.railway.app

class TerasBot(commands.AutoShardedBot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.session = None
        self.db_client = None
        self.twitch_token = None

    async def get_twitch_token(self):
        """Hakee Access Tokenin Twitchiltä sovelluksen tunnistautumista varten."""
        url = f"https://id.twitch.tv/oauth2/token?client_id={TWITCH_CLIENT_ID}&client_secret={TWITCH_CLIENT_SECRET}&grant_type=client_credentials"
        try:
            async with self.session.post(url) as resp:
                data = await resp.json()
                self.twitch_token = data.get("access_token")
                logger.info("✅ Twitch Access Token päivitetty.")
        except Exception as e:
            logger.error(f"❌ Virhe Twitch-tokenin haussa: {e}")

    async def subscribe_twitch(self, user_id):
        """Tilaa Live (online) ja Offline tapahtumat Twitchiltä EventSubin kautta."""
        if not self.twitch_token: 
            await self.get_twitch_token()
        
        headers = {
            "Client-ID": TWITCH_CLIENT_ID,
            "Authorization": f"Bearer {self.twitch_token}",
            "Content-Type": "application/json"
        }
        
        # Tilataan molemmat tapahtumatyypit
        for sub_type in ["stream.online", "stream.offline"]:
            payload = {
                "type": sub_type,
                "version": "1",
                "condition": {"broadcaster_user_id": str(user_id)},
                "transport": {
                    "method": "webhook",
                    "callback": f"{APP_URL}/callback",
                    "secret": "terastupa_secret_123"
                }
            }
            async with self.session.post("https://api.twitch.tv/helix/eventsub/subscriptions", json=payload, headers=headers) as resp:
                if resp.status == 202:
                    logger.info(f"🔔 Tilattu {sub_type} käyttäjälle {user_id}")
                else:
                    error_text = await resp.text()
                    logger.error(f"❌ Virhe tilauksessa ({sub_type}): {error_text}")

    async def setup_hook(self):
        # Yhdistetään tietokantaan ja API-sessioon
        if self.session is None: self.session = aiohttp.ClientSession()
        if self.db_client is None: self.db_client = AsyncIOMotorClient(MONGO_URL)
        
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        await self.get_twitch_token()

        # Ladataan kaikki Cogsit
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

        # --- WEB-PALVELIN (Twitch Webhookit & Railway Health Check) ---
        app = web.Application()
        app.add_routes([
            web.get('/', lambda r: web.json_response({"status": "online"})),
            web.post('/callback', self.twitch_webhook)
        ])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', PORT).start()
        logger.info(f"🌐 Web-palvelin aktiivinen portissa {PORT}")

    async def twitch_webhook(self, request):
        """Käsittelee Twitchiltä tulevat ilmoitukset (Live/Offline)."""
        try:
            data = await request.json()
        except:
            return web.Response(status=400)
        
        # Twitchin EventSub-vahvistus (haaste)
        if "challenge" in data:
            return web.Response(text=data["challenge"])

        event = data.get("event", {})
        sub_type = data.get("subscription", {}).get("type")
        user_id = event.get("broadcaster_user_id")

        twitch_cog = self.get_cog("Twitch")
        if not twitch_cog:
            return web.Response(status=200)

        if sub_type == "stream.online":
            logger.info(f"📺 Twitch: {event.get('broadcaster_user_name')} aloitti striimin!")
            await twitch_cog.send_live_notification(event)
        
        elif sub_type == "stream.offline":
            logger.info(f"🌑 Twitch: Käyttäjä {user_id} lopetti striimin. Poistetaan ilmoitus...")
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
        bot.run(DISCORD_TOKEN)
