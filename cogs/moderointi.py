import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="wanted", description="🚨 Etsintäkuuluta käyttäjä!")
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member):
        palkkio = random.randint(1000, 100000)
        embed = discord.Embed(title="🚨 WANTED - ETSINTÄKUULUTETTU", color=0xe74c3c)
        embed.set_image(url=kayttaja.display_avatar.url)
        embed.add_field(name="Kohde", value=kayttaja.mention)
        embed.add_field(name="Palkkio", value=f"${palkkio}")
        embed.set_footer(text="Elävänä tai kuolleena")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="vankila", description="🔒 Heitä käyttäjä vankilaan")
    async def vankila(self, interaction: discord.Interaction, kayttaja: discord.Member):
        embed = discord.Embed(title="🔒 Kiven sisään!", description=f"{kayttaja.mention} on tuomittu elinkautiseen!", color=0x2c3e50)
        embed.set_image(url="https://i.imgur.com/83uI6C9.gif")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tyhjenna", description="🧹 Poista viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"🧹 Poistettu {len(deleted)} viestiä.", ephemeral=True)

    @app_commands.command(name="jaahy", description="⏳ Laita käyttäjä jäähylle (timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        await kayttaja.timeout(discord.utils.utcnow() + asyncio.timedelta(minutes=minuutit))
        await interaction.response.send_message(f"⏳ {kayttaja.mention} on laitettu {minuutit} minuutin jäähylle.")

    @app_commands.command(name="banni", description="🚫 Porttikielto käyttäjälle")
    @app_commands.checks.has_permissions(ban_members=True)
    async def banni(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await kayttaja.ban(reason=syy)
        await interaction.response.send_message(f"🚫 {kayttaja.name} on bannattu. Syy: {syy}")

    @app_commands.command(name="unban", description="🔓 Poista porttikielto")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str):
        user = await self.bot.fetch_user(kayttaja_id)
        await interaction.guild.unban(user)
        await interaction.response.send_message(f"🔓 Porttikielto poistettu käyttäjältä {user.name}.")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
