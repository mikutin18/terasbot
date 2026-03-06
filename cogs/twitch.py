# twitch.py (Kick.py on identtinen, vaihda vain nimet)
import discord
from discord import app_commands
from discord.ext import commands

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="massatwitch")
    async def mt(self, interaction: discord.Interaction):
        await interaction.response.send_message("📺 Massaseuranta päällä.")

    @app_commands.command(name="twitch_lisaa")
    async def ta(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.send_message(f"✅ Lisätty Twitch: {nimi}")

    @app_commands.command(name="twitch_lista")
    async def tl(self, interaction: discord.Interaction):
        await interaction.response.send_message("📺 Seurattavat kanavat: -")

    @app_commands.command(name="twitch_tyhjenna")
    async def tc(self, interaction: discord.Interaction):
        await interaction.response.send_message("🗑️ Twitch-lista tyhjennetty.")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
