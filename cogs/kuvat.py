import discord
from discord import app_commands
from discord.ext import commands

class Kuvat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vankila", description="⛓️ Laita joku vankilaan")
    async def jail(self, interaction: discord.Interaction, kayttaja: discord.Member = None):
        kayttaja = kayttaja or interaction.user
        await interaction.response.send_message(f"⛓️ **{kayttaja.display_name}** on heitetty kaltereiden taakse!")

    @app_commands.command(name="siteeraa", description="📜 Tee hieno sitaatti viestistä")
    async def quote(self, interaction: discord.Interaction, teksti: str, kuka: str):
        await interaction.response.send_message(f'📜 "{teksti}" - *{kuka}*')

    @app_commands.command(name="lause", description="✍️ Generoi satunnainen viisaus")
    async def sentence(self, interaction: discord.Interaction):
        await interaction.response.send_message("✍️ *'Se joka striimaa, hän myös voittaa.'*")

async def setup(bot):
    await bot.add_cog(Kuvat(bot))
