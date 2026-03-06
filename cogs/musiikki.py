import discord
from discord import app_commands
from discord.ext import commands

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="soita", description="🎵 Toista musiikkia")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.send_message(f"🎵 Soitetaan: **{haku}**")

    @app_commands.command(name="pysäytä", description="🛑 Lopeta musiikki")
    async def stop(self, interaction: discord.Interaction):
        await interaction.response.send_message("🛑 Lopetettu.")

    @app_commands.command(name="jono", description="📜 Näytä jono")
    async def queue(self, interaction: discord.Interaction):
        await interaction.response.send_message("📜 Jono on tyhjä.")

    @app_commands.command(name="ohita", description="⏭️ Ohita kappale")
    async def skip(self, interaction: discord.Interaction):
        await interaction.response.send_message("⏭️ Ohitettu.")

    @app_commands.command(name="tauko", description="⏸️ Tauota")
    async def pause(self, interaction: discord.Interaction):
        await interaction.response.send_message("⏸️ Tauolla.")

    @app_commands.command(name="jatka", description="▶️ Jatka")
    async def resume(self, interaction: discord.Interaction):
        await interaction.response.send_message("▶️ Jatkuu.")

    @app_commands.command(name="tyhjenna_jono", description="🗑️ Tyhjennä jono")
    async def clear(self, interaction: discord.Interaction):
        await interaction.response.send_message("🗑️ Tyhjennetty.")

    @app_commands.command(name="voimakkuus", description="🔊 Säädä ääntä")
    async def vol(self, interaction: discord.Interaction, taso: int):
        await interaction.response.send_message(f"🔊 Volyymi: {taso}%")

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
