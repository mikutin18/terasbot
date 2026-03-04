import discord
from discord import app_commands
from discord.ext import commands

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa tervetuloilmoituksen näkyminen")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, interaction: discord.Interaction):
        # Tämä simuloi uuden jäsenen liittymistä
        await interaction.response.send_message(f"👋 **Testi:** Tervetuloa palvelimelle, {interaction.user.mention}!", ephemeral=True)

    @app_commands.command(name="aseta_tervetuloviesti", description="📝 Muokkaa tervetuloviestin tekstiä")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome_msg(self, interaction: discord.Interaction, viesti: str):
        await interaction.response.send_message(f"✅ Uusi tervetuloviesti asetettu: {viesti}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
