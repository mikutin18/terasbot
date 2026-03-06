import discord
from discord import app_commands
from discord.ext import commands

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tikettipaneeli")
    async def ticket(self, interaction: discord.Interaction):
        await interaction.response.send_message("🎫 Tikettipaneeli luotu!")

    @app_commands.command(name="tunnustus")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        await interaction.response.send_message("🕵️ Tunnustus lähetetty anonyymisti.", ephemeral=True)
        await interaction.channel.send(f"🕵️ **Anonyymi tunnustus:** {viesti}")

    @app_commands.command(name="kysely")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.send_message(f"📊 **Kysely:** {kysymys}")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
