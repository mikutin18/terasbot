import discord
from discord import app_commands
from discord.ext import commands

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="soita", description="🎵 Toista musiikkia")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.send_message(f"🎵 Etsitään: {haku}")

    @app_commands.command(name="pysäytä", description="🛑 Lopeta musiikki")
    async def stop(self, interaction: discord.Interaction):
        await interaction.response.send_message("🛑 Lopetettu.")

    @app_commands.command(name="jono", description="📜 Näytä jono")
    async def queue(self, interaction: discord.Interaction):
        await interaction.response.send_message("📜 Jono tyhjä.")

    @app_commands.command(name="ohita", description="⏭️ Ohita kappale")
    async def skip(self, interaction: discord.Interaction):
        await interaction.response.send_message("⏭️ Ohitettu.")

    @app_commands.command(name="tauko", description="⏸️ Tauota musiikki")
    async def pause(self, interaction: discord.Interaction):
        await interaction.response.send_message("⏸️ Tauolla.")

    @app_commands.command(name="jatka", description="▶️ Jatka toistoa")
    async def resume(self, interaction: discord.Interaction):
        await interaction.response.send_message("▶️ Jatkuu.")

    @app_commands.command(name="tyhjenna_jono", description="🗑️ Tyhjennä musiikkijono")
    async def clear_q(self, interaction: discord.Interaction):
        await interaction.response.send_message("🗑️ Jono tyhjennetty.")

    @app_commands.command(name="voimakkuus", description="🔊 Säädä ääntä")
    async def vol(self, interaction: discord.Interaction, taso: int):
        await interaction.response.send_message(f"🔊 Volyymi: {taso}%")

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
