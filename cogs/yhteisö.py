import discord
from discord import app_commands
from discord.ext import commands
import random

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ehdota", description="💡 Jätä ehdotus palvelimelle")
    async def suggest(self, interaction: discord.Interaction, ehdotus: str):
        # Tähän voisi lisätä logiikan lähettää viesti asetetulle ehdotuskanavalle
        await interaction.response.send_message(f"✅ Ehdotuksesi on vastaanotettu: {ehdotus}")

    @app_commands.command(name="kysy_nyt", description="❓ Esitä kysymys botille")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        vastaukset = ["Kyllä", "Ei", "Ehkä", "En osaa sanoa", "Ehdottomasti!", "Siltä näyttää.", "Ei missään nimessä."]
        await interaction.response.send_message(f"**Kysymys:** {kysymys}\n**Vastaus:** {random.choice(vastaukset)}")

    @app_commands.command(name="tunnustus", description="🤫 Lähetä anonyymi tunnustus")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        # Ephemeral=True varmistaa, että vain käyttäjä näkee kuittauksen
        await interaction.response.send_message("✅ Tunnustus lähetetty anonyymisti!", ephemeral=True)
        # Voit lisätä tähän kanavan ID:n, jonne tunnustukset ohjataan

    @app_commands.command(name="kysely", description="📊 Luo nopea kyllä/ei kysely")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="📊 Kysely", description=kysymys, color=0x2d55ff)
        embed.set_footer(text=f"Kysyjänä: {interaction.user.display_name}")
        await interaction.response.send_message(embed=embed)
        # Lisätään reaktiot viestiin heti lähetyksen jälkeen
        viesti = await interaction.original_response()
        await viesti.add_reaction("✅")
        await viesti.add_reaction("❌")

    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa tervetuloviestin ulkoasua")
    async def test_welcome(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"👋 Hei {interaction.user.mention}! Tältä tervetuloviesti näyttää.", ephemeral=True)

    # Tikettikomennot listattu tässä yhteisö-kategoriassa ohjeen mukaisesti
    @app_commands.command(name="tikettipaneeli", description="📩 Luo tikettipaneeli kanavalle")
    @app_commands.checks.has_permissions(administrator=True)
    async def ticket_panel(self, interaction: discord.Interaction):
        await interaction.response.send_message("📩 Tikettijärjestelmä on aktivoitu tässä kanavassa!")

    @app_commands.command(name="sulje_tiketti", description="🔒 Sulje aktiivinen tiketti")
    async def close_ticket(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔒 Tämä tiketti suljetaan...")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
