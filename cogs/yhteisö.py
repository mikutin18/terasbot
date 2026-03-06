import discord
from discord import app_commands
from discord.ext import commands

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysely", description="📊 Luo kysely")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.send_message(f"📊 **Kysely:** {kysymys}")

    @app_commands.command(name="tunnustus", description="🕵️ Lähetä anonyymi viesti")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        await interaction.response.send_message("✅ Lähetetty anonyymisti!", ephemeral=True)

    @app_commands.command(name="tikettipaneeli", description="🎫 Luo tikettipaneeli")
    async def ticket(self, interaction: discord.Interaction):
        await interaction.response.send_message("🎫 Tikettijärjestelmä valmiina.")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
