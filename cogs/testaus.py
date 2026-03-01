import discord
from discord.ext import commands
from discord import app_commands

class Testaus(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testaa_tervetuloa", description="🧪 Simuloi tervetuloviestin lähetystä (vain admin)")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        """Kutsuu Welcome-cogin logiikkaa nykyiselle käyttäjälle."""
        await interaction.response.defer(ephemeral=True)
        
        # Haetaan Welcome-moduuli botin lataamista cogeista
        welcome_cog = self.bot.get_cog("Welcome")
        
        if not welcome_cog:
            return await interaction.followup.send(
                "❌ **Virhe:** Welcome-moduulia ei ole ladattu. Varmista, että `cogs/welcome.py` on olemassa.", 
                ephemeral=True
            )

        try:
            # Kutsutaan welcome.py:n metodia, joka hoitaa kuvan ja napit
            # Käytetään interaction.useria kohteena, jotta näet miltä viesti näyttää sinulle
            await welcome_cog.send_welcome_message(interaction.user)
            await interaction.followup.send("✅ Testiviesti lähetetty tervetulokanavalle!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ **Testi epäonnistui:** {e}", ephemeral=True)

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Testaa yhteys MongoDB-tietokantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        """Varmistaa, että botti saa yhteyden tietokantaan."""
        await interaction.response.defer(ephemeral=True)
        try:
            # Kokeillaan laskea dokumentit konfiguraatiosta
            count = await self.bot.config_col.count_documents({})
            await interaction.followup.send(f"✅ Tietokantayhteys kunnossa! Löydetty `{count}` palvelimen asetukset.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Tietokantavirhe: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Testaus(bot))