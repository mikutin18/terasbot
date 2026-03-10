import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002

    @app_commands.command(name="ohje", description="📖 Kaikki komennot")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(title="TeräsBot — Ohjekirja", color=0x2ecc71)
        embed.add_field(name="🛡️ Moderointi", value="`/vankila`, `/wanted`, `/tyhjenna`, `/banni`", inline=False)
        embed.add_field(name="🎲 Viihde", value="`/rakkausmittari`, `/noppa`, `/vitsi`, `/ennustus`", inline=False)
        embed.add_field(name="🎵 Musiikki", value="`/soita`, `/pysäytä`, `/liity`", inline=False)
        embed.set_footer(text="Käytä /komento suorittaaksesi toiminnon.")

        await interaction.response.send_message(embed=embed)

        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(title="🛠️ KEHITTÄJÄTYÖKALUT", color=0x34495e)
            dev_embed.add_field(name="Admin", value="`/reboot`, `/force_sync`, `/statsit`, `/palvelimet`")
            dev_embed.set_footer(text="Tämä näkyy vain sinulle.")
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
