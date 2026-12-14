import discord
from discord import app_commands
from discord.ext import commands
from datetime import timedelta

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vankila", description="🔒 Heitä käyttäjä vankilaan")
    async def vankila(self, interaction: discord.Interaction, kayttaja: discord.Member):
        embed = discord.Embed(title="🔒 Kiven sisään!", description=f"{kayttaja.mention} on tuomittu elinkautiseen!", color=0x2c3e50)
        embed.set_image(url="https://i.imgur.com/83uI6C9.gif")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tyhjenna", description="🧹 Poista viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        if isinstance(interaction.channel, discord.TextChannel):
            await interaction.response.defer(ephemeral=True)
            deleted = await interaction.channel.purge(limit=maara)
            await interaction.followup.send(f"🗑️ Poistettu {len(deleted)} viestiä.", ephemeral=True)
        else:
            await interaction.response.send_message("Tätä komentoa voi käyttää vain tekstikanavilla.", ephemeral=True)

    @app_commands.command(name="jaahy", description="⏳ Laita käyttäjä jäähylle (timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        duration = timedelta(minutes=minuutit)
        await kayttaja.timeout(duration)
        await interaction.response.send_message(f"⏳ {kayttaja.mention} on laitettu {minuutit} minuutin jäähylle.")

    @app_commands.command(name="banni", description="🔨 Porttikielto käyttäjälle")
    @app_commands.checks.has_permissions(ban_members=True)
    async def banni(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await kayttaja.ban(reason=syy)
        await interaction.response.send_message(f"🔨 {kayttaja.name} on bannattu. Syy: {syy}")

    @app_commands.command(name="unban", description="🔓 Poista porttikielto")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str):
        if interaction.guild:
            user = await self.bot.fetch_user(int(kayttaja_id))
            await interaction.guild.unban(user)
            await interaction.response.send_message(f"🔓 Porttikielto poistettu käyttäjältä {user.name}.")
        else:
            await interaction.response.send_message("Virhe: Komentoa ei voitu suorittaa.")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))