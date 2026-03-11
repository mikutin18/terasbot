import discord
from discord.ext import commands
from discord import app_commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import logging
from dotenv import load_dotenv
import traceback

# 1. PAKOTETTU YMPÄRISTÖMUUTTUJIEN LATAUS
# Tämä hakee .env tiedoston polun suhteessa main.py tiedostoon
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path=env_path)

# Asetetaan lokitus
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

# Debug-tulosteet käynnistykseen (poista nämä kun kaikki toimii)
if os.path.exists(env_path):
    logger.info(f"✅ .env-tiedosto tunnistettu polussa: {env_path}")
else:
    logger.error(f"❌ .env-tiedostoa EI LÖYTYNYT polusta: {env_path}")

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        self.db = None
        self.config_col = None
        self.db_client = None

    async def setup_hook(self):
        # 1. Tietokantayhteys (MongoDB)
        mongo_uri = os.getenv("MONGO_URL") or os.getenv("MONGODB_URI")
        if mongo_uri:
            try:
                self.db_client = AsyncIOMotorClient(mongo_uri)
                self.db = self.db_client["terasbot_db"]
                self.config_col = self.db["server_configs"]
                logger.info("✅ MongoDB yhteys alustettu.")
            except Exception as e:
                logger.error(f"❌ MongoDB virhe: {e}")
        else:
            logger.warning("⚠️ MONGO_URL puuttuu .env-tiedostosta.")
        
        self.tree.on_error = self.on_app_command_error
        
        # 3. Ladataan laajennukset
        cogs_dir = os.path.join(os.path.dirname(__file__), 'cogs')
        if os.path.exists(cogs_dir):
            for filename in os.listdir(cogs_dir):
                if filename.endswith('.py') and not filename.startswith('__'):
                    try:
                        await self.load_extension(f"cogs.{filename[:-3]}")
                        logger.info(f"✅ Ladattu: {filename}")
                    except Exception as e:
                        logger.error(f"❌ Virhe moduulissa {filename}: {e}")
        else:
            logger.warning("⚠️ 'cogs' kansiota ei löytynyt.")

    async def on_ready(self):
        logger.info(f"🚀 {self.user} on livenä!")
        try:
            synced = await self.tree.sync()
            logger.info(f"🔄 Synkronoitu globaalisti: {len(synced)} komentoa.")
        except Exception as e:
            logger.error(f"❌ Synkronointivirhe: {e}")

    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        # Haetaan lokikanavan ID ympäristömuuttujista tai käytetään oletusta
        log_channel_id = int(os.getenv("ADMIN_LOG_ID", 1481264629920432248))
        
        orig_error = getattr(error, 'original', error)
        error_traceback = "".join(traceback.format_exception(type(orig_error), orig_error, orig_error.__traceback__))
        
        embed = discord.Embed(
            title="⚠️ Järjestelmävirhe havaittu", 
            color=0xff0000,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Komento", value=f"/{interaction.command.name if interaction.command else 'Tuntematon'}", inline=True)
        embed.add_field(name="Käyttäjä", value=f"{interaction.user} (`{interaction.user.id}`)", inline=True)
        
        clean_traceback = error_traceback[:4000]
        embed.description = f"**Virheviesti:**\n```python\n{clean_traceback}\n```"

        try:
            channel = self.get_channel(log_channel_id) or await self.fetch_channel(log_channel_id)
            if channel:
                await channel.send(embed=embed)
        except Exception as e:
            logger.error(f"❌ Lokiviestin lähetys epäonnistui: {e}")

        error_user_msg = "❌ Komennon suorituksessa tapahtui virhe. Virhe on raportoitu ylläpidolle."
        try:
            if interaction.response.is_done():
                await interaction.followup.send(error_user_msg, ephemeral=True)
            else:
                await interaction.response.send_message(error_user_msg, ephemeral=True)
        except Exception as e:
            logger.error(f"❌ Käyttäjälle vastaaminen epäonnistui: {e}")

# Botin käynnistys
async def main():
    bot = TerasBot()
    token = os.getenv("DISCORD_TOKEN")
    
    if not token:
        logger.error("❌ DISCORD_TOKEN on tyhjä! Tarkista .env tiedosto.")
        return
    
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
