import discord
from discord.ext import commands
from discord import app_commands
import time

class Ekstrat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="synkkaa", description="🔄 Pakota Slash-komentojen synkronointi")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa uudelleen!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Testaa yhteys tietokantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        start = time.perf_counter()
        try:
            await self.bot.db_client.admin.command('ping')
            end = time.perf_counter()
            await interaction.response.send_message(f"✅ Tietokantayhteys kunnossa! Viive: {(end - start) * 1000:.2f}ms")
        except Exception as e:
            await interaction.response.send_message(f"❌ Tietokantavirhe: {e}")

    @app_commands.command(name="testaa_tervehdys", description="👋 Testaa tervetuloviestin näkymistä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervehdys(self, interaction: discord.Interaction):
        # Tämä kutsuu tervetulo-cogin tapahtumaa manuaalisesti
        welcome_cog = self.bot.get_cog('Welcome')
        if welcome_cog:
            await welcome_cog.on_member_join(interaction.user)
            await interaction.response.send_message("✅ Tervetulotesti suoritettu!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Tervetulo-moduulia ei ole ladattu.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Ekstrat(bot))
