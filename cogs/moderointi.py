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

    @app_commands.command(name="jaahy", description="⏳ Laita käyttäjä jäähylle")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        import datetime
        await kayttaja.timeout(datetime.timedelta(minutes=minuutit))
        await interaction.response.send_message(f"⏳ {kayttaja.display_name} on jäähdytyksellä {minuutit} min.")

    @app_commands.command(name="potki", description="👢 Potki käyttäjä")
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await kayttaja.kick(reason=syy)
        await interaction.response.send_message(f"👢 {kayttaja.display_name} potkittu.")

    @app_commands.command(name="banni", description="🔨 Anna porttikielto")
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await interaction.guild.ban(kayttaja, reason=syy)
        await interaction.response.send_message(f"🔨 {kayttaja.display_name} bannattu.")

    @app_commands.command(name="unban", description="🔓 Poista banni ID:llä")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str):
        user = await self.bot.fetch_user(int(kayttaja_id))
        await interaction.guild.unban(user)
        await interaction.response.send_message(f"🔓 Porttikielto poistettu: {user.name}")

    @app_commands.command(name="kayttaja_info", description="👤 Näytä käyttäjän tiedot")
    async def user_info(self, interaction: discord.Interaction, kayttaja: discord.Member = None):
        kayttaja = kayttaja or interaction.user
        await interaction.response.send_message(f"👤 **Nimi:** {kayttaja.name}\nLiittynyt: {kayttaja.joined_at.strftime('%d.%m.%Y')}")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
