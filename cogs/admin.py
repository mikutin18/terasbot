import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002

    @app_commands.command(name="reboot", description="Käynnistä botti uudelleen (Vain omistaja)")
    async def reboot(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="force_sync", description="Pakota komentojen päivitys")
    async def sync(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa.")

async def setup(bot):
    await bot.add_cog(Admin(bot))
