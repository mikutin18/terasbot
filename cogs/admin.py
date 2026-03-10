import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # ⚠️ LAITA TÄHÄN OMA KÄYTTÄJÄ-ID (Klikkaa nimeäsi -> Kopioi ID)
        self.owner_id = 398595888953557002

    @app_commands.command(name="synkkaa", description="🔄 Päivitä komennot")
    async def synkkaa(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")

    @app_commands.command(name="reboot", description="🔌 Käynnistä uudelleen")
    async def reboot(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        await interaction.response.send_message("🚀 Käynnistetään...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
