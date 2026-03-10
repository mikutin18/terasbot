import discord
from discord import app_commands
from discord.ext import commands
import random

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="wanted", description="Etsintäkuuluta käyttäjä!")
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member):
        palkkio = random.randint(1000, 100000)
        embed = discord.Embed(title="🚨 WANTED - ETSINTÄKUULUTETTU", color=0xe74c3c)
        embed.set_image(url=kayttaja.display_avatar.url)
        embed.add_field(name="Kohde", value=kayttaja.mention)
        embed.add_field(name="Palkkio", value=f"${palkkio}")
        embed.set_footer(text="Elävänä tai kuolleena")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="vankila", description="Heitä käyttäjä vankilaan")
    async def vankila(self, interaction: discord.Interaction, kayttaja: discord.Member):
        embed = discord.Embed(title="🔒 Vankilaan!", description=f"{kayttaja.mention} on tuomittu elinkautiseen!", color=0x2c3e50)
        embed.set_image(url="https://i.imgur.com/83uI6C9.gif") # Vankila-gif
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tyhjenna", description="Poista viestejä")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"🧹 Siivottu {len(deleted)} viestiä.")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
