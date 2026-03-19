import discord
from discord import app_commands
from discord.ext import commands
import sys
import os
import asyncio

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="synkkaa", description="🔄 Päivitä kaikki Slash-komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        """Käsinsynkronointi, jos uudet komennot eivät näy heti."""
        await interaction.response.defer(ephemeral=True)
        try:
            # Synkronoi globaalisti
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu **{len(synced)}** komentoa onnistuneesti! (Voi kestää hetken päivittyä kaikille).")
            print(f"DEBUG: Manuaalinen synkronointi suoritettu: {len(synced)} komentoa.")
        except Exception as e:
            await interaction.followup.send(f"❌ Synkronointivirhe: `{e}`")

    @app_commands.command(name="testaa_tietokanta", description="📡 Testaa reaaliaikainen yhteys MongoDB-tietokantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_db(self, interaction: discord.Interaction):
        """Varmistaa, että AI-muisti ja asetukset pystyvät tallentumaan."""
        await interaction.response.defer(ephemeral=True)
        try:
            # Käytetään main.py:ssä luotua clientia pingaukseen
            await self.bot.mongo_client.admin.command('ping')
            await interaction.followup.send("✅ **MongoDB-yhteys: OK!** Tietokanta vastaa ja on valmis tallentamaan dataa.")
        except Exception as e:
            await interaction.followup.send(f"❌ **MongoDB-yhteysvirhe:** `{e}`\nTarkista MONGODB_URI ja IP-oikeudet.")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        """Sulkee ja käynnistää prosessin uudelleen. Toimii erinomaisesti Railwaylla."""
        await interaction.response.send_message("🔄 **TeräsBot käynnistyy uudelleen...** Tämä kestää noin 5-10 sekuntia.")
        
        # Pieni viive, jotta Discord ehtii rekisteröidä viestin lähetyksen
        await asyncio.sleep(2)
        
        print("INFO: Käyttäjä pyysi restarttia. Käynnistetään prosessi uudelleen...")
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
