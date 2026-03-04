import discord
from discord import app_commands
from discord.ext import commands

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ehdota", description="💡 Lähetä kehitysehdotus")
    async def suggest(self, interaction: discord.Interaction, ehdotus: str):
        await interaction.response.send_message("💡 Ehdotus lähetetty!", ephemeral=True)
        await interaction.channel.send(f"💡 **Uusi ehdotus:** {ehdotus}")

    @app_commands.command(name="tunnustus", description="🕵️ Lähetä nimetön tunnustus")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        await interaction.response.send_message("🕵️ Tunnustus lähetetty nimettömänä.", ephemeral=True)
        await interaction.channel.send(f"🕵️ **Nimetön tunnustus:** {viesti}")

    @app_commands.command(name="kysy_nyt", description="❓ Kysy jotain yhteisöltä")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.send_message(f"❓ **{interaction.user.display_name} kysyy:** {kysymys}")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
