import discord
from discord import app_commands
from discord.ext import commands

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ehdota", description="💡 Lähetä kehitysehdotus")
    async def suggest(self, interaction: discord.Interaction, ehdotus: str):
        embed = discord.Embed(title="💡 Uusi ehdotus", description=ehdotus, color=0x00ff00)
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        await interaction.response.send_message("Kiitos ehdotuksesta!", ephemeral=True)
        # Tähän voi lisätä kanavan haun aseta_ehdotuskanava -asetuksesta
        await interaction.channel.send(embed=embed)

    @app_commands.command(name="tunnustus", description="🕵️ Lähetä nimetön tunnustus")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        embed = discord.Embed(title="🕵️ Nimetön tunnustus", description=viesti, color=0x2f3136)
        await interaction.response.send_message("Tunnustus lähetetty!", ephemeral=True)
        await interaction.channel.send(embed=embed)

    @app_commands.command(name="kysy_nyt", description="❓ Kysy jotain botilta tai yhteisöltä")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.send_message(f"❓ **{interaction.user.display_name} kysyy:** {kysymys}")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
