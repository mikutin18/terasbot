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
        self._synced = False 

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
            logger.warning("⚠️ MONGO_URL puuttuu Railwayn muuttujista.")
        
        # 2. Virheen käsittelijän asetus
        self.tree.on_error = self.on_app_command_error

        # 3. GLOBAALI BLACKLIST-TARKISTUS
        # Tämä estää estettyjä käyttäjiä käyttämästä mitään slash-komentoja
        @self.tree.interaction_check
        async def blacklist_check(interaction: discord.Interaction):
            if not self.db:
                return True # Jos DB ei toimi, sallitaan käyttö
            
            blacklisted = await self.db.blacklist.find_one({"_id": interaction.user.id})
            if blacklisted:
                await interaction.response.send_message(
                    f"🚫 Sinut on estetty käyttämästä tätä bottia.\nSyy: `{blacklisted.get('syy', 'Ei ilmoitettu')}`", 
                    ephemeral=True
                )
                return False
            return True
        
        # 4. Laajennusten (Cogs) lataus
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
        
        # Kehityspalvelimen ID Railwaysta
        dev_guild_id = os.getenv("DEV_GUILD_ID")

        if not self._synced:
            try:
                if dev_guild_id:
                    # Synkronoidaan vain testipalvelimelle (VÄLITÖN)
                    guild = discord.Object(id=int(dev_guild_id))
                    self.tree.copy_global_to(guild=guild)
                    synced = await self.tree.sync(guild=guild)
                    logger.info(f"⚡ Kehitystila: Synkronoitu {len(synced)} komentoa palvelimelle {dev_guild_id}")
                else:
                    # Globaali synkronointi
                    synced = await self.tree.sync()
                    logger.info(f"🌍 Globaali tila: Synkronoitu {len(synced)} slash-komentoa.")
                
                self._synced = True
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
        # Ohitetaan virheilmoitus, jos kyseessä on blacklist-esto
        if isinstance(error, app_commands.CheckFailure):
            return 

        if isinstance(error, app_commands.MissingPermissions):
            return await interaction.response.send_message(
                f"❌ Sinulta puuttuu oikeudet: `{', '.join(error.missing_permissions)}`", 
                ephemeral=True
            )

        orig_error = getattr(error, 'original', error)
        error_traceback = "".join(traceback.format_exception(type(orig_error), orig_error, orig_error.__traceback__))
        
        log_channel_id = int(os.getenv("ADMIN_LOG_ID", 0))
        
        embed = discord.Embed(
            title="⚠️ Järjestelmävirhe havaittu", 
            color=0xff0000,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Komento", value=f"/{interaction.command.name if interaction.command else 'Tuntematon'}", inline=True)
        embed.add_field(name="Käyttäjä", value=f"{interaction.user} (`{interaction.user.id}`)", inline=True)
        
        clean_traceback = error_traceback[:1000] 
        embed.description = f"**Virheviesti:**\n```python\n{clean_traceback}\n```"

        if log_channel_id != 0:
            try:
                channel = self.get_channel(log_channel_id) or await self.fetch_channel(log_channel_id)
                if channel:
                    await channel.send(embed=embed)
            except Exception as e:
                logger.error(f"❌ Lokiviestin lähetys epäonnistui: {e}")

        error_user_msg = "❌ Komennon suorituksessa tapahtui odottamaton virhe. Raportti on lähetetty ylläpidolle."
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(error_user_msg, ephemeral=True)
            else:
                await interaction.followup.send(error_user_msg, ephemeral=True)
        except Exception:
            pass

# 3. KÄYNNISTYS
async def main():
    bot = TerasBot()
    token = os.getenv("DISCORD_TOKEN") or os.getenv("TOKEN")
    
    if not token:
        logger.critical("❌ DISCORD_TOKEN puuttuu! Botti ei voi käynnistyä.")
        return
    
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
