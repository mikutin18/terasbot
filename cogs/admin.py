import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="synkkaa", description="🔄 Päivitä kaikki Slash-komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        """Käsinsynkronointi, jos uudet komennot eivät näy heti."""
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu **{len(synced)}** komentoa onnistuneesti!")
        except Exception as e:
            await interaction.followup.send(f"❌ Synkronointivirhe: `{e}`")

    @app_commands.command(name="testaa_tietokanta", description="📡 Testaa reaaliaikainen yhteys MongoDB-tietokantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_db(self, interaction: discord.Interaction):
        """Varmistaa, että AI-muisti ja asetukset pystyvät tallentumaan."""
        await interaction.response.defer(ephemeral=True)
        try:
            # Käytetään main.py:ssä luotua clientia
            await self.bot.mongo_client.admin.command('ping')
            await interaction.followup.send("✅ MongoDB-yhteys: **OK!** Tietokanta vastaa.")
        except Exception as e:
            await interaction.followup.send(f"❌ MongoDB-yhteysvirhe: `{e}`")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen (Railway)")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        """Käynnistää prosessin uudelleen. Railway poimii tämän ja käynnistää säiliön uusiksi."""
        await interaction.response.send_message("🔄 Käynnistetään TERÄSBOT uudelleen... Hetki pieni.")
        # Tämä sulkee nykyisen prosessin ja Python käynnistää sen uudelleen samoilla argumenteilla
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
