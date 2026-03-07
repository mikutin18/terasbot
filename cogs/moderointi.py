import discord
from discord import app_commands
from discord.ext import commands

class Moderointi(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @app_commands.command(name="vankila")
    async def jail(self, interaction: discord.Interaction, k: discord.Member): await interaction.response.send_message(f"🔒 {k.mention} vankilaan.")
    @app_commands.command(name="wanted")
    async def wanted(self, interaction: discord.Interaction, k: discord.Member): await interaction.response.send_message(f"🤠 Etsintäkuulutettu: {k.mention}")
    @app_commands.command(name="tyhjenna")
    async def clr(self, interaction: discord.Interaction, m: int):
        await interaction.channel.purge(limit=m)
        await interaction.response.send_message(f"🧹 {m} viestiä poistettu.", ephemeral=True)
    @app_commands.command(name="jaahy")
    async def tm(self, interaction: discord.Interaction, k: discord.Member, min: int): await interaction.response.send_message(f"⏳ {k.mention} jäähylle {min} min.")
    @app_commands.command(name="banni")
    async def bn(self, interaction: discord.Interaction, k: discord.Member): await interaction.response.send_message(f"🚫 {k.mention} bännätty.")
    @app_commands.command(name="unban")
    async def ubn(self, interaction: discord.Interaction, id: str): await interaction.response.send_message(f"🔓 Banni poistettu: {id}")
    @app_commands.command(name="potki")
    async def kk(self, interaction: discord.Interaction, k: discord.Member): await interaction.response.send_message(f"👢 {k.mention} potkittu.")

async def setup(bot): await bot.add_cog(Moderointi(bot))
