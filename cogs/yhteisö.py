import discord
from discord import app_commands
from discord.ext import commands

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ehdota", description="💡 Jätä ehdotus palvelimelle")
    async def suggest(self, interaction: discord.Interaction, ehdotus: str):
        # Tähän voisi lisätä tietokantatallennuksen tai viestin lähetyksen tietylle kanavalle
        await interaction.response.send_message(f"✅ Ehdotuksesi on vastaanotettu: {ehdotus}")

    @app_commands.command(name="kysy_nyt", description="❓ Esitä kysymys botille")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        import random
        vastaukset = ["Kyllä", "Ei", "Ehkä", "En osaa sanoa", "Ehdottomasti!"]
        await interaction.response.send_message(f"**Kysymys:** {kysymys}\n**Vastaus:** {random.choice(vastaukset)}")

    @app_commands.command(name="tunnustus", description="🤫 Lähetä anonyymi tunnustus")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        await interaction.response.send_message("✅ Tunnustus lähetetty anonyymisti!", ephemeral=True)
        # Tähän kanava mihin tunnustus menee:
        # channel = self.bot.get_channel(id)
        # await channel.send(f"🤫 **Anonyymi tunnustus:** {viesti}")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
