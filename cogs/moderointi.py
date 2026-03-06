import discord
from discord import app_commands
from discord.ext import commands

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tyhjenna", description="🗑️ Poista viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def purge(self, interaction: discord.Interaction, määrä: int):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=määrä)
        await interaction.followup.send(f"✅ Poistettu {len(deleted)} viestiä.")

    @app_commands.command(name="jaahy", description="⏳ Laita käyttäjä jäähylle")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        aika = datetime.timedelta(minutes=minuutit)
        await kayttaja.timeout(aika)
        await interaction.response.send_message(f"⏳ {kayttaja.mention} on asetettu jäähylle {minuutit} minuutiksi.")

    @app_commands.command(name="vankila", description="🚓 Laita käyttäjä virtuaalivankilaan")
    async def jail(self, interaction: discord.Interaction, kayttaja: discord.Member):
        embed = discord.Embed(title="🚓 Häkki heilahti!", description=f"{kayttaja.mention} joutui kaltereiden taakse!", color=0x2b2d31)
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="wanted", description="📜 Tee käyttäjästä etsintäkuulutus")
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member):
        embed = discord.Embed(title="📜 WANTED", description=f"Etsintäkuulutettu: **{kayttaja.display_name}**", color=0x8b4513)
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="banni", description="🔨 Anna pysyvä porttikielto")
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await kayttaja.ban(reason=syy)
        await interaction.response.send_message(f"🔨 {kayttaja.mention} on bännätty. Syy: {syy}")

    @app_commands.command(name="unban", description="🔓 Poista bännit ID:llä")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, id: str):
        user = await self.bot.fetch_user(id)
        await interaction.guild.unban(user)
        await interaction.response.send_message(f"🔓 Käyttäjän {user.name} bännit poistettu.")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
