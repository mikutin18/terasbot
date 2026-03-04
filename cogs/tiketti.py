import discord
from discord import app_commands
from discord.ext import commands

class Tiketti(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tikettipaneeli", description="📩 Luo tikettipaneeli")
    @app_commands.checks.has_permissions(administrator=True)
    async def ticket_panel(self, interaction: discord.Interaction):
        await interaction.response.send_message("📩 Tikettijärjestelmä on nyt aktivoitu tälle kanavalle.")

    @app_commands.command(name="sulje_tiketti", description="🔒 Sulje avoin tiketti")
    async def close_ticket(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔒 Tiketti suljetaan...")

async def setup(bot):
    await bot.add_cog(Tiketti(bot))
