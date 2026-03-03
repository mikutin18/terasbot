import discord
from discord.ext import commands
from discord import app_commands

class Extrat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testaa_tervehdys", description="👋 Testaa tervetuloviestiä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervehdys(self, interaction: discord.Interaction):
        welcome_cog = self.bot.get_cog('Welcome')
        if welcome_cog:
            await welcome_cog.on_member_join(interaction.user)
            await interaction.response.send_message("✅ Testi lähetetty!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Welcome-moduulia ei löytynyt.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Extrat(bot))
