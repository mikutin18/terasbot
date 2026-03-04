import discord
from discord import app_commands
from discord.ext import commands

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tyhjenna", description="🧹 Poista viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def clear(self, interaction: discord.Interaction, maara: int):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Poistettu {len(deleted)} viestiä.")

    @app_commands.command(name="jaahy", description="⏳ Laita käyttäjä jäähylle (timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        import datetime
        duration = datetime.timedelta(minutes=minuutit)
        await kayttaja.timeout(duration)
        await interaction.response.send_message(f"⏳ **{kayttaja.display_name}** asetettu jäähylle {minuutit} minuutiksi.")

    @app_commands.command(name="potki", description="👢 Potki käyttäjä palvelimelta")
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await kayttaja.kick(reason=syy)
        await interaction.response.send_message(f"👢 **{kayttaja.display_name}** on potkittu. Syy: {syy}")

    @app_commands.command(name="banni", description="🔨 Anna porttikielto")
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await kayttaja.ban(reason=syy)
        await interaction.response.send_message(f"🔨 **{kayttaja.display_name}** on bannattu. Syy: {syy}")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
