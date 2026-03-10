import discord
from discord import app_commands
from discord.ext import commands
import random

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="rakkausmittari", description="Testaa yhteensopivuus!")
    async def love(self, interaction: discord.Interaction, kohde: discord.Member):
        prosentti = random.randint(0, 100)
        sydamet = "❤️" * (prosentti // 10)
        await interaction.response.send_message(f"💘 **{interaction.user.display_name}** + **{kohde.display_name}** = {prosentti}% \n{sydamet}")

    @app_commands.command(name="noppa", description="Heitä noppaa")
    async def noppa(self, interaction: discord.Interaction):
        tulos = random.randint(1, 6)
        await interaction.response.send_message(f"🎲 Nopan tulos: {tulos}")

    @app_commands.command(name="vitsi", description="Kerro huono vitsi")
    async def vitsi(self, interaction: discord.Interaction):
        vitsit = ["Mitä yhteistä on tietokoneella ja pakastealtaalla? - Molemmat menevät jumiin, jos niihin koskee liikaa.", "Miksi itit-miehet eivät harrasta hiihtoa? - Koska he pelkäävät Windowsin jäätymistä."]
        await interaction.response.send_message(random.choice(vitsit))

async def setup(bot):
    await bot.add_cog(Viihde(bot))
