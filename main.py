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
        
        # Alustetaan botti. Prefix on !, mutta pääpaino on slash-komennoissa (/)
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
        
        # 2. Aktivoidaan globaali virheenkuuntelija (Slash-komennot)
        self.tree.on_error = self.on_app_command_error
        
        # 3. Ladataan kaikki laajennukset cogs-kansiosta
        if os.path.exists('./cogs'):
            for filename in os.listdir('./cogs'):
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

    # --- TÄMÄ FUNKTIO KÄSITTELEE VIRHEET JA LÄHETTÄÄ LOKIT ---
    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        # Lokikanavan ID
        log_channel_id = 1481264629920432248
        
        # 1. Muodostetaan virheviestin traceback
        # CommandInvokeError käärii todellisen virheen sisäänsä, haetaan se
        orig_error = getattr(error, 'original', error)
        error_traceback = "".join(traceback.format_exception(type(orig_error), orig_error, orig_error.__traceback__))
        
        # Luodaan punainen Embed-ilmoitus ylläpidolle
        embed = discord.Embed(
            title="⚠️ Järjestelmävirhe havaittu", 
            color=0xff0000,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Komento", value=f"/{interaction.command.name if interaction.command else 'Tuntematon'}", inline=True)
        embed.add_field(name="Käyttäjä", value=f"{interaction.user} (`{interaction.user.id}`)", inline=True)
        embed.add_field(name="Palvelin", value=f"{interaction.guild.name if interaction.guild else 'Yksityisviesti'}", inline=False)
        
        # Discord Embedin description raja on 4096 merkkiä
        clean_traceback = error_traceback[:4000]
        embed.description = f"**Virheviesti:**\n```python\n{clean_traceback}\n```"

        # 2. Yritetään lähettää lokiviesti kanavalle
        try:
            # get_channel hakee välimuistista, fetch_channel hakee API:sta jos välimuisti on tyhjä
            channel = self.get_channel(log_channel_id)
            if not channel:
                channel = await self.fetch_channel(log_channel_id)
            
            if channel:
                await channel.send(embed=embed)
        except Exception as e:
            logger.error(f"❌ Lokiviestin lähetys epäonnistui: {e}")

        # 3. KUITTATAAN INTERAKTIO (Tämä poistaa 'miettii' tilan käyttäjältä)
        error_user_msg = "❌ Komennon suorituksessa tapahtui virhe. Virhe on raportoitu ylläpidolle."
        
        try:
            if interaction.response.is_done():
                # Jos komento on jo ehtinyt vastata (esim. deferattu), käytetään followupia
                await interaction.followup.send(error_user_msg, ephemeral=True)
            else:
                # Jos komento ei ole vielä vastannut, lähetetään suora vastaus
                await interaction.response.send_message(error_user_msg, ephemeral=True)
        except Exception as e:
            logger.error(f"❌ Käyttäjälle vastaaminen epäonnistui: {e}")

# Botin käynnistys
async def main():
    bot = TerasBot()
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        logger.error("❌ DISCORD_TOKEN puuttuu ympäristömuuttujista!")
        return
    
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
