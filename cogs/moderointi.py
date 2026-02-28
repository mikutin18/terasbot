import discord
from discord.ext import commands
from discord import app_commands
import datetime

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tyhjenna", description="🧹 Siivoa kanavalta jopa 100 viestiä kerralla")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        if maara < 1 or maara > 100:
            return await interaction.response.send_message("❌ Määrän pitää olla 1-100 väliltä.", ephemeral=True)
        
        # Kerrotaan Discordille että botilla kestää hetki siivota, ettei komento kaadu aikakatkaisuun
        await interaction.response.defer(ephemeral=True) 
        
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Siivottu {len(deleted)} viestiä kanavalta!")

    @app_commands.command(name="jaahy", description="⏱️ Laita häirikkö väliaikaiselle jäähylle (Timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def jaahy(self, interaction: discord.Interaction, jasen: discord.Member, minuutit: int, syy: str = "Ei syytä annettu"):
        kesto = datetime.timedelta(minutes=minuutit)
        try:
            await jasen.timeout(kesto, reason=syy)
            await interaction.response.send_message(f"⏱️ **{jasen.mention}** passitettiin jäähylle {minuutit} minuutiksi. Syy: {syy}")
        except Exception as e:
            await interaction.response.send_message("❌ En voinut laittaa käyttäjää jäähylle. (Hänellä on ehkä ylemmät oikeudet kuin minulla!)", ephemeral=True)

    @app_commands.command(name="potki", description="👢 Anna jäsenelle kenkää palvelimelta")
    @app_commands.checks.has_permissions(kick_members=True)
    async def potki(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä annettu"):
        try:
            await jasen.kick(reason=syy)
            await interaction.response.send_message(f"👢 **{jasen.name}** potkittiin pihalle. Syy: {syy}")
        except Exception as e:
            await interaction.response.send_message("❌ En voinut potkia tätä käyttäjää. (Hän on ehkä admin tai minulta puuttuu oikeus!)", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderointi(bot))