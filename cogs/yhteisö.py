import discord
from discord import app_commands
from discord.ext import commands

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ehdota", description="💡 Lähetä ehdotus")
    async def suggest(self, interaction: discord.Interaction, ehdotus: str):
        await interaction.response.send_message("💡 Ehdotus lähetetty!", ephemeral=True)

    @app_commands.command(name="tunnustus", description="🕵️ Lähetä tunnustus")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        await interaction.response.send_message("🕵️ Tunnustus lähetetty!", ephemeral=True)

    @app_commands.command(name="kysy_nyt", description="❓ Kysy jotain")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.send_message(f"❓ **Kysymys:** {kysymys}")

    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa tervetuloilmoitus")
    async def test_w(self, interaction: discord.Interaction):
        await interaction.response.send_message("👋 Tervetuloilmoitus testattu!")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
