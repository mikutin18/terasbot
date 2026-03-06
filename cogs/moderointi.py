import discord
from discord import app_commands
from discord.ext import commands

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vankila")
    async def jail(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"🔒 {kayttaja.mention} on vankilassa!")

    @app_commands.command(name="wanted")
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"🤠 WANTED: {kayttaja.mention}")

    @app_commands.command(name="tyhjenna")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def clear(self, interaction: discord.Interaction, maara: int):
        await interaction.channel.purge(limit=maara)
        await interaction.response.send_message(f"🧹 Poistettu {maara} viestiä.", ephemeral=True)

    @app_commands.command(name="jaahy")
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        await interaction.response.send_message(f"⏳ {kayttaja.mention} jäähylle {minuutit} min.")

    @app_commands.command(name="banni")
    async def ban(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"🚫 {kayttaja.mention} bännätty.")

    @app_commands.command(name="unban")
    async def unban(self, interaction: discord.Interaction, id: str):
        await interaction.response.send_message(f"🔓 Banni poistettu ID:ltä {id}.")

    @app_commands.command(name="potki")
    async def kick(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"👢 {kayttaja.mention} potkittu.")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
