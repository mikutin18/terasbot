import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import datetime

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tyhjenna", description="🧹 Poista viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        if maara < 1 or maara > 100:
            return await interaction.response.send_message("❌ Valitse määrä väliltä 1-100.", ephemeral=True)
            
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"🧹 Poistettu {len(deleted)} viestiä.", ephemeral=True)

    @app_commands.command(name="jaahy", description="⏳ Laita käyttäjä jäähylle")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        try:
            duration = datetime.timedelta(minutes=minuutit)
            await kayttaja.timeout(duration)
            await interaction.response.send_message(f"⏳ {kayttaja.mention} on laitettu {minuutit} minuutin jäähylle.")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="potki", description="👢 Potki käyttäjä palvelimelta")
    @app_commands.checks.has_permissions(kick_members=True)
    async def potki(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await kayttaja.kick(reason=syy)
        await interaction.response.send_message(f"👢 {kayttaja.name} on potkittu. Syy: {syy}")

    @app_commands.command(name="banni", description="🚫 Porttikielto käyttäjälle")
    @app_commands.checks.has_permissions(ban_members=True)
    async def banni(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await kayttaja.ban(reason=syy)
        await interaction.response.send_message(f"🚫 {kayttaja.name} on bannattu. Syy: {syy}")

    @app_commands.command(name="unban", description="🔓 Poista porttikielto (ID:llä)")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str):
        try:
            user = await self.bot.fetch_user(kayttaja_id)
            await interaction.guild.unban(user)
            await interaction.response.send_message(f"🔓 Porttikielto poistettu käyttäjältä {user.name}.")
        except:
            await interaction.response.send_message("❌ Käyttäjää ei löytynyt tai hänellä ei ole porttikieltoa.")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
