import os
import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
from aiohttp import web
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Loggausasetukset
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')
load_dotenv()

# Ympäristömuuttujat
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
MONGO_URL = os.getenv("MONGO_URL")
PORT = int(os.getenv("PORT", 8080))
TWITCH_CLIENT_ID = os.getenv("TWITCH_CLIENT_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET")
APP_URL = os.getenv("APP_URL")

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
        """Hakee uuden Access Tokenin Twitchiltä."""
        url = f"https://id.twitch.tv/oauth2/token?client_id={TWITCH_CLIENT_ID}&client_secret={TWITCH_CLIENT_SECRET}&grant_type=client_credentials"
        async with self.session.post(url) as resp:
            data = await resp.json()
            self.twitch_token = data.get("access_token")
            logger.info("✅ Twitch Access Token päivitetty.")

    async def setup_hook(self):
        """Botin alustustoiminnot käynnistyksessä."""
        if self.session is None: 
            self.session = aiohttp.ClientSession()
        
        if self.db_client is None: 
            self.db_client = AsyncIOMotorClient(MONGO_URL)
        
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        await self.get_twitch_token()

        # Ladataan laajennukset cogs-kansiosta
        if os.path.exists('./cogs'):
            for filename in os.listdir('./cogs'):
                if filename.endswith('.py'):
                    try:
                        await self.load_extension(f'cogs.{filename[:-3]}')
                        logger.info(f"📦 Ladattu: {filename}")
                    except Exception as e:
                        logger.error(f"❌ Virhe ladattaessa {filename}: {e}")

        # Web-palvelin
        app = web.Application()
        app.add_routes([
            web.get('/', lambda r: web.json_response({"status": "online"})),
            web.post('/callback', self.twitch_webhook)
        ])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', PORT).start()
        logger.info(f"🌐 Web-palvelin käynnissä portissa {PORT}")

    async def twitch_webhook(self, request):
        """Käsittelee Twitchin ilmoitukset."""
        data = await request.json()
        if "challenge" in data:
            return web.Response(text=data["challenge"])

        # Tähän väliin tulee logiikka ilmoitusten välittämisestä Twitch-cogille
        return web.Response(status=200)

    async def on_ready(self):
        logger.info(f"🤖 Kirjauduttu sisään: {self.user}")
        # Synkronoidaan komennot kerran käynnistyksessä
        try:
            synced = await self.tree.sync()
            logger.info(f"⚡ Synkronoitu {len(synced)} slash-komentoa.")
        except Exception as e:
            logger.error(f"❌ Slash-synkronointi epäonnistui: {e}")

# Luodaan botti-olio
bot = TerasBot()

# Lisätään sync-komento manuaalisesti, jotta se löytyy varmasti
@bot.tree.command(name="sync", description="Päivitä botin komennot Discordiin")
@app_commands.checks.has_permissions(administrator=True)
async def sync_command(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    try:
        synced = await bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Virhe: {e}", ephemeral=True)

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
