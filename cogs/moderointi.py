import discord
from discord import app_commands
from discord.ext import commands
import datetime

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="siivoa", description="🧹 Poista viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def clear(self, interaction: discord.Interaction, maara: int):
        await interaction.response.defer(ephemeral=True)
        # Rajoitetaan määrä järkeväksi (max 100 kerralla)
        if maara > 100: maara = 100
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Poistettu {len(deleted)} viestiä.")

    @app_commands.command(name="jaahy", description="⏳ Laita käyttäjä jäähylle")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        try:
            await kayttaja.timeout(datetime.timedelta(minutes=minuutit))
            await interaction.response.send_message(f"⏳ {kayttaja.display_name} on jäähdytyksellä {minuutit} min.")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="potki", description="👢 Potki käyttäjä palvelimelta")
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await kayttaja.kick(reason=syy)
        await interaction.response.send_message(f"👢 {kayttaja.display_name} potkittu. Syy: {syy}")

    @app_commands.command(name="banni", description="🔨 Anna porttikielto")
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await interaction.guild.ban(kayttaja, reason=syy)
        await interaction.response.send_message(f"🔨 {kayttaja.display_name} bannattu. Syy: {syy}")

    @app_commands.command(name="unban", description="🔓 Poista banni ID:llä")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str):
        try:
            user = await self.bot.fetch_user(int(kayttaja_id))
            await interaction.guild.unban(user)
            await interaction.response.send_message(f"🔓 Porttikielto poistettu: {user.name}")
        except:
            await interaction.response.send_message("❌ Käyttäjää ei löytynyt tai ID on väärä.")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
