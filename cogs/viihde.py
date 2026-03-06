import discord
from discord import app_commands
from discord.ext import commands
import random

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="noppa")
    async def dice(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🎲 Silmäluku: {random.randint(1,6)}")

    @app_commands.command(name="kolikko")
    async def coin(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🪙 Tulos: {random.choice(['Kruuna', 'Klaava'])}")

    @app_commands.command(name="rakkausmittari")
    async def love(self, interaction: discord.Interaction, nimi1: str, nimi2: str):
        await interaction.response.send_message(f"❤️ Rakkaus: {random.randint(0,100)}%")

    @app_commands.command(name="lause")
    async def sentence(self, interaction: discord.Interaction):
        await interaction.response.send_message("✨ Tänään on loistava päivä koodata!")

    @app_commands.command(name="läpsäise")
    async def slap(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"✋ Läpsäisit käyttäjää {kayttaja.mention}!")

    @app_commands.command(name="kasipallo")
    async def ball8(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.send_message(f"🎱 Tulos: Ehdottomasti.")

    @app_commands.command(name="kps")
    async def rps(self, interaction: discord.Interaction, valinta: str):
        await interaction.response.send_message(f"✊ Valitsit: {valinta}. Botti voitti!")

    @app_commands.command(name="siteeraa")
    async def quote(self, interaction: discord.Interaction):
        await interaction.response.send_message("💬 'Aika on rahaa.'")

    @app_commands.command(name="palvelin_info")
    async def srv_info(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"ℹ️ Palvelin: {interaction.guild.name}")

    @app_commands.command(name="sää")
    async def weather(self, interaction: discord.Interaction, kaupunki: str):
        await interaction.response.send_message(f"☀️ Sää kohteessa {kaupunki}: +20°C")

    @app_commands.command(name="uutiset")
    async def news(self, interaction: discord.Interaction):
        await interaction.response.send_message("📰 Maailmalla kaikki hyvin.")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
