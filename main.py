import discord
from discord.ext import commands
from discord import app_commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import logging
from dotenv import load_dotenv
import traceback

# Ladataan ympäristömuuttujat ja asetetaan lokitus
load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        # Prefix on !, mutta pääpaino on slash-komennoissa (/)
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.db = None
        self.config_col = None

    async def setup_hook(self):
        # 1. Tietokantayhteys (MongoDB)
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        self.db_client = AsyncIOMotorClient(mongo_uri)
        self.db = self.db_client["terasbot_db"]
        self.config_col = self.db["server_configs"]
        
        # 2. Aktivoidaan globaali virheenkuuntelija (Slash-komennot)
        self.tree.on_error = self.on_app_command_error
        
        # 3. Ladataan kaikki laajennukset cogs-kansiosta
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py') and not filename.startswith('__'):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    logger.info(f"✅ Ladattu: {filename}")
                except Exception as e:
                    logger.error(f"❌ Virhe moduulissa {filename}: {e}")

    # --- TÄMÄ FUNKTIO LÄHETTÄÄ VIRHEET KANAVALLESI ---
    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        # Päivitetty uusi lokikanavan ID
        log_channel_id = 1481264629920432248
        channel = self.get_channel(log_channel_id)
        
        # Luodaan punainen Embed-ilmoitus virheestä
        embed = discord.Embed(title="⚠️ Järjestelmävirhe havaittu", color=0xff0000)
        embed.add_field(name="Komento", value=f"/{interaction.command.name if interaction.command else 'Tuntematon'}", inline=True)
        embed.add_field(name="Käyttäjä", value=f"{interaction.user} (`{interaction.user.id}`)", inline=True)
        embed.add_field(name="Palvelin", value=f"{interaction.guild.name if interaction.guild else 'Yksityisviesti'}", inline=False)
        
        # Napataan virheen traceback (mistä kohtaa koodia se hajosi)
        # Rajataan pituutta siltä varalta, että virheviesti on todella pitkä
        error_msg = "".join(traceback.format_exception(type(error), error, error.__traceback__))
        embed.description = f"**Virheviesti:**\n
