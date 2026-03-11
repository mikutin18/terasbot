import discord
from discord.ext import commands
from discord import app_commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import logging
import traceback
from dotenv import load_dotenv

# 1. YMPÄRISTÖMUUTTUJAT
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path=env_path)

# Lokitusasetukset
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(name)s: %(message)s'
)
logger = logging.getLogger('terasbot')

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        
        super().__init__(
            command_prefix="!", 
            intents=intents, 
            help_command=None
        )
        
        self.db_client = None
        self.db = None
        self.config_col = None
        self._synced = False # Estää moninkertaisen synkronoinnin

    async def setup_hook(self):
        # 1. Tietokantayhteys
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
        
        # 2. Virheen käsittelijän asetus
        self.tree.on_error = self.on_app_command_error
        
        # 3. Laajennusten (Cogs) lataus
        cogs_dir = os.path.join(os.path.dirname(__file__), 'cogs')
        if os.path.exists(cogs_dir):
            for filename in os.listdir(cogs_dir):
                if filename.endswith('.py') and not filename.startswith('__'):
                    try:
                        await self.load_extension(f"cogs.{filename[:-3]}")
                        logger.info(f"✅ Ladattu moduuli: {filename}")
                    except Exception as e:
                        logger.error(f"❌ Virhe moduulissa {filename}: {e}")
        else:
            logger.warning("⚠️ 'cogs' kansiota ei löytynyt.")

    async def on_ready(self):
        logger.info(f"🚀 {self.user} on livenä (ID: {self.user.id})")
        
        # Synkronoidaan komennot vain kerran käynnistyksen yhteydessä
        if not self._synced:
            try:
                synced = await self.tree.sync()
                self._synced = True
                logger.info(f"🔄 Synkronoitu globaalisti: {len(synced)} slash-komentoa.")
            except Exception as e:
                logger.error(f"❌ Synkronointivirhe: {e}")

    async def close(self):
        """Sammuttaa botin ja sulkee tietokantayhteydet siististi."""
        logger.info("🛑 Sammutetaan bottia...")
        if self.db_client:
            self.db_client.close()
            logger.info("💾 MongoDB-yhteys suljettu.")
        await super().close()

    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        # 1. Tarkistetaan onko kyseessä käyttäjän oikeusvirhe (ei tarvitse täyttä lokitusta)
        if isinstance(error, app_commands.MissingPermissions):
            return await interaction.response.send_message(
                f"❌ Sinulta puuttuu oikeudet: `{', '.join(error.missing_permissions)}`", 
                ephemeral=True
            )

        # 2. Muut virheet: Generoidaan traceback
        orig_error = getattr(error, 'original', error)
        error_traceback = "".join(traceback.format_exception(type(orig_error), orig_error, orig_error.__traceback__))
        
        # Lokikanavan ID ympäristömuuttujasta
        log_channel_id = int(os.getenv("ADMIN_LOG_ID", 0))
        
        embed = discord.Embed(
            title="⚠️ Järjestelmävirhe havaittu", 
            color=0xff0000,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Komento", value=f"/{interaction.command.name if interaction.command else 'Tuntematon'}", inline=True)
        embed.add_field(name="Käyttäjä", value=f"{interaction.user} (`{interaction.user.id}`)", inline=True)
        
        # Rajoitetaan pituus Discordin rajoihin
        clean_traceback = error_traceback[:1000] 
        embed.description = f"**Virheviesti:**\n```python\n{clean_traceback}\n```"

        # Lähetetään loki ylläpidolle
        if log_channel_id != 0:
            try:
                channel = self.get_channel(log_channel_id) or await self.fetch_channel(log_channel_id)
                if channel:
                    await channel.send(embed=embed)
            except Exception as e:
                logger.error(f"❌ Lokiviestin lähetys epäonnistui: {e}")

        # Vastataan käyttäjälle
        error_user_msg = "❌ Komennon suorituksessa tapahtui odottamaton virhe. Raportti on lähetetty ylläpidolle."
        try:
            if interaction.response.is_done():
                await interaction.followup.send(error_user_msg, ephemeral=True)
            else:
                await interaction.response.send_message(error_user_msg, ephemeral=True)
        except Exception:
            pass

# 3. KÄYNNISTYS
async def main():
    bot = TerasBot()
    token = os.getenv("DISCORD_TOKEN")
    
    if not token:
        logger.critical("❌ DISCORD_TOKEN puuttuu! Botti ei voi käynnistyä.")
        return
    
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # Tulee tänne kun painat Ctrl+C
        pass
