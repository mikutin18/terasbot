import discord
from discord import app_commands
from discord.ext import commands
import random

class Viihde(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @app_commands.command(name="noppa")
    async def dice(self, interaction: discord.Interaction): await interaction.response.send_message(f"🎲 {random.randint(1,6)}")
    @app_commands.command(name="kolikko")
    async def coin(self, interaction: discord.Interaction): await interaction.response.send_message(f"🪙 {random.choice(['Kruuna','Klaava'])}")
    @app_commands.command(name="rakkausmittari")
    async def love(self, interaction: discord.Interaction, k: discord.Member): await interaction.response.send_message(f"❤️ {random.randint(0,100)}%")
    @app_commands.command(name="läpsäise")
    async def slap(self, interaction: discord.Interaction, k: discord.Member): await interaction.response.send_message(f"✋ Läpsäisit: {k.mention}")
    @app_commands.command(name="kasipallo")
    async def ball(self, interaction: discord.Interaction, k: str): await interaction.response.send_message(f"🎱 {random.choice(['Kyllä','Ei','Ehkä'])}")
    @app_commands.command(name="kps")
    async def rps(self, interaction: discord.Interaction, v: str): await interaction.response.send_message(f"✂️ Valitsit {v}, minä {random.choice(['kivi','paperi','sakset'])}")
    @app_commands.command(name="lause")
    async def txt(self, interaction: discord.Interaction): await interaction.response.send_message("✨ Hieno päivä!")
    @app_commands.command(name="siteeraa")
    async def quote(self, interaction: discord.Interaction, s: str): await interaction.response.send_message(f"💬 \"{s}\" - {interaction.user.name}")
    @app_commands.command(name="palvelin_info")
    async def srv(self, interaction: discord.Interaction): await interaction.response.send_message(f"🏰 {interaction.guild.name} | 👥 {interaction.guild.member_count}")
    @app_commands.command(name="sää")
    async def wtr(self, interaction: discord.Interaction, k: str): await interaction.response.send_message(f"☀️ Sää {k}: +20°C")
    @app_commands.command(name="uutiset")
    async def nws(self, interaction: discord.Interaction): await interaction.response.send_message("📰 TeräsBot v3.0 on livenä!")

async def setup(bot): await bot.add_cog(Viihde(bot))
