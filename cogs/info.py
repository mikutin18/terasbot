import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @app_commands.command(name="bot_info")
    async def b_info(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=discord.Embed(title="🤖 TeräsBot v3.0", description="47 komentoa | AI | MongoDB", color=0x2d55ff))

async def setup(bot): await bot.add_cog(Info(bot))
