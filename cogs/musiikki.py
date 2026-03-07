import discord
from discord import app_commands
from discord.ext import commands

class Musiikki(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @app_commands.command(name="soita")
    async def p(self, interaction: discord.Interaction, h: str): await interaction.response.send_message(f"🎵 Soitetaan: {h}")
    @app_commands.command(name="pysäytä")
    async def s(self, interaction: discord.Interaction): await interaction.response.send_message("🛑 Stop.")
    @app_commands.command(name="jono")
    async def q(self, interaction: discord.Interaction): await interaction.response.send_message("📜 Jono tyhjä.")
    @app_commands.command(name="ohita")
    async def sk(self, interaction: discord.Interaction): await interaction.response.send_message("⏭️ Ohitettu.")
    @app_commands.command(name="tauko")
    async def ps(self, interaction: discord.Interaction): await interaction.response.send_message("⏸️ Tauko.")
    @app_commands.command(name="jatka")
    async def r(self, interaction: discord.Interaction): await interaction.response.send_message("▶️ Jatkuu.")
    @app_commands.command(name="tyhjenna_jono")
    async def cq(self, interaction: discord.Interaction): await interaction.response.send_message("🗑️ Tyhjennetty.")
    @app_commands.command(name="voimakkuus")
    async def v(self, interaction: discord.Interaction, t: int): await interaction.response.send_message(f"🔊 {t}%")

async def setup(bot): await bot.add_cog(Musiikki(bot))
