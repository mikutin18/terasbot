import discord
from discord import app_commands
from discord.ext import commands

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="soita", description="🎵 Toista musiikkia")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.send_message(f"🔍 Etsitään: **{haku}**")

    @app_commands.command(name="pysäytä", description="🛑 Lopeta toisto ja poistu")
    async def stop(self, interaction: discord.Interaction):
        await interaction.response.send_message("🛑 Toisto lopetettu.")

    @app_commands.command(name="jono", description="📜 Näytä nykyinen jono")
    async def queue(self, interaction: discord.Interaction):
        await interaction.response.send_message("📜 Jono on tyhjä.")

    @app_commands.command(name="ohita", description="⏭️ Ohita nykyinen kappale")
    async def skip(self, interaction: discord.Interaction):
        await interaction.response.send_message("⏭️ Kappale ohitettu.")

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
