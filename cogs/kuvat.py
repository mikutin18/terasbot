import discord
from discord import app_commands
from discord.ext import commands

class Kuvat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vankila", description="⛓️ Heitä joku vankilaan")
    async def jail(self, interaction: discord.Interaction, kayttaja: discord.Member = None):
        kayttaja = kayttaja or interaction.user
        await interaction.response.send_message(f"⛓️ **{kayttaja.display_name}** joutui vankilaan!")

    @app_commands.command(name="wanted", description="🕵️ Etsintäkuulutus")
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member = None):
        kayttaja = kayttaja or interaction.user
        await interaction.response.send_message(f"🕵️ **{kayttaja.display_name}** on nyt ETSINTÄKUULUTETTU!")

    @app_commands.command(name="siteeraa", description="📜 Tee sitaatti")
    async def siteeraa(self, interaction: discord.Interaction, teksti: str, kuka: str):
        await interaction.response.send_message(f'📜 "{teksti}" - **{kuka}**')

    @app_commands.command(name="lause", description="✍️ Generoi lause")
    async def lause(self, interaction: discord.Interaction):
        await interaction.response.send_message("✍️ 'Parempi striimi kädessä kuin kymmenen tallennetta kovalevyllä.'")

async def setup(bot):
    await bot.add_cog(Kuvat(bot))
