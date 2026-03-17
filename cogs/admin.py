import discord
from discord.ext import commands
from discord import app_commands
import sys, os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # Poistettu 'aseta_tervetuloa' täältä, koska se on jo muualla
    # Poistettu 'ohje' täältä, koska se on jo muualla

    @app_commands.command(name="synkkaa", description="🔄 Päivitä komennot (Slash-sync)")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")

    @app_commands.command(name="testaa_tietokanta", description="📡 Testaa yhteys MongoDB:hen")
    async def test_db(self, interaction: discord.Interaction):
        await interaction.response.defer()
        try:
            await self.bot.mongo_client.admin.command('ping')
            await interaction.followup.send("✅ MongoDB Yhteys: **OK!**")
        except Exception as e:
            await interaction.followup.send(f"❌ MongoDB Virhe: `{e}`")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...")
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
