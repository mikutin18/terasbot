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
TWITCH_CLIENT_ID = os.getenv("TWITCH_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_SECRET")
APP_URL = os.getenv("APP_URL")
ADMIN_LOGI_ID = os.getenv("ADMIN_LOGI_ID")

class TerasBot(commands.AutoShardedBot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.session = None
        self.db_client = None
        self.twitch_token = None

    async def admin_log(self, viesti):
        """Lähettää lokiviestin ylläpitokanavalle."""
        if ADMIN_LOGI_ID:
            try:
                kanava = self.get_channel(int(ADMIN_LOGI_ID))
                if kanava:
                    embed = discord.Embed(description=viesti, color=0x2d55ff)
                    await kanava.send(embed=embed)
            except Exception as e:
                logger.error(f"Virhe admin-lokiviestin lähetyksessä: {e}")

    async def get_twitch_token(self):
        """Hakee Access Tokenin Twitchiltä."""
        url = f"https://id.twitch.tv/oauth2/token?client_id={TWITCH_CLIENT_ID}&client_secret={TWITCH_CLIENT_SECRET}&grant_type=client_credentials"
        try:
            async with self.session.post(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    self.twitch_token = data.get("access_token")
                    logger.info("✅ Twitch Access Token päivitetty.")
                else:
                    await self.admin_log(f"❌ **Twitch-virhe:** Tokenin haku epäonnistui (Status: {resp.status})")
        except Exception as e:
            logger.error(f"Virhe Twitch-tokenin haussa: {e}")

    async def subscribe_twitch(self, user_id):
        """Tilaa Live ja Offline tapahtumat Twitchiltä."""
        if not self.twitch_token: await self.get_twitch_token()
        
        headers = {
            "Client-ID": TWITCH_CLIENT_ID,
            "Authorization": f"Bearer {self.twitch_token}",
            "Content-Type": "application/json"
        }
        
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
                    logger.error(f"❌ Tilausvirhe: {await resp.text()}")

    async def setup_hook(self):
        if self.session is None: self.session = aiohttp.ClientSession()
        if self.db_client is None: self.db_client = AsyncIOMotorClient(MONGO_URL)
        
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        await self.get_twitch_token()

        if os.path.exists('./cogs'):
            for filename in os.listdir('./cogs'):
                if filename.endswith('.py'):
                    try:
                        await self.load_extension(f'cogs.{filename[:-3]}')
                        logger.info(f"⚙️ Ladattu ratas: {filename}")
                    except Exception as e:
                        logger.error(f"❌ Virhe ladattaessa {filename}: {e}")

        await self.tree.sync()

        # Web-palvelin
        app = web.Application()
        app.add_routes([
            web.get('/', lambda r: web.json_response({"status": "online"})),
            web.post('/callback', self.twitch_webhook)
        ])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', PORT).start()

    async def twitch_webhook(self, request):
        try:
            data = await request.json()
        except:
            return web.Response(status=400)

        if "challenge" in data: return web.Response(text=data["challenge"])

        event = data.get("event", {})
        sub_type = data.get("subscription", {}).get("type")
        user_name = event.get("broadcaster_user_name")
        user_id = event.get("broadcaster_user_id")

        twitch_cog = self.get_cog("Twitch")
        if twitch_cog:
            if sub_type == "stream.online":
                await self.admin_log(f"📺 **Twitch:** {user_name} aloitti striimin.")
                await twitch_cog.send_live_notification(event)
            elif sub_type == "stream.offline":
                await self.admin_log(f"🌑 **Twitch:** Striimaaja (ID: {user_id}) lopetti. Poistetaan ilmoitus.")
                await twitch_cog.remove_offline_notification(user_id)

        return web.Response(status=200)

bot = TerasBot()
bot.run(DISCORD_TOKEN)
