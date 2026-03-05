import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
from aiohttp import web
import os

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client_id = os.environ.get("TWITCH_ID")
        self.client_secret = os.environ.get("TWITCH_SECRET")
        self.base_url = os.environ.get("APP_URL")
        self.access_token = None

    @app_commands.command(name="twitch_lisaa", description="➕ Lisää kanava seurantaan")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.send_message(f"✅ **{nimi}** lisätty seurantaan!", ephemeral=True)

    @app_commands.command(name="twitch_lista", description="📜 Näytä seurattavat kanavat")
    async def twitch_list(self, interaction: discord.Interaction):
        await interaction.response.send_message("💜 Seurattavat kanavat: (Lista haetaan...)")

    @app_commands.command(name="twitch_tyhjenna", description="🧹 Poista kaikki seurannat")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_clear(self, interaction: discord.Interaction):
        await interaction.response.send_message("🧹 Twitch-seurantalista tyhjennetty.")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
