import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="reboot", description="🔄 Käynnistä botti uudelleen (Vain ylläpito)")
    @app_commands.checks.has_permissions(administrator=True)
    async def reboot(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään bottia uudelleen... Hetki pieni.")
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="force_sync", description="🔄 Pakota Slash-komentojen synkronointi")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")

    @app_commands.command(name="palvelimet", description="📋 Näytä palvelimet joilla botti on")
    @app_commands.checks.has_permissions(administrator=True)
    async def guilds(self, interaction: discord.Interaction):
        lista = "\n".join([f"{g.name} ({g.member_count} jäsentä)" for g in self.bot.guilds])
        await interaction.response.send_message(f"**Botin palvelimet:**\n{lista}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
