import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # MUUTETTU: bot_info -> tietoa_botista (koska nimi ei saa alkaa bot_ tai cog_)
    @app_commands.command(name="bot_info", description="ℹ️ Tietoja TeräsBotista")
    async def tietoa_botista(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot v3.0", 
            description="Moderni ja interaktiivinen Discord-botti.", 
            color=0x2d55ff
        )
        embed.add_field(name="Versio", value="2026.1", inline=True)
        embed.add_field(name="Kieli", value="Python / Discord.py", inline=True)
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Info(bot))
