import discord
from discord.ext import commands
from discord import app_commands

class Testaus(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # MUUTETTU NIMI: testaa_tervetuloa -> debug_tervetuloa
    @app_commands.command(name="debug_tervetuloa", description="🧪 Syvätestaa tervetuloviesti")
    @app_commands.checks.has_permissions(administrator=True)
    async def debug_tervetuloa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        welcome_cog = self.bot.get_cog("Welcome")
        
        if not welcome_cog:
            return await interaction.followup.send("❌ Welcome-moduulia ei ole ladattu.", ephemeral=True)

        try:
            await welcome_cog.send_welcome_message(interaction.user)
            await interaction.followup.send("✅ Debug-testi lähetetty!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}", ephemeral=True)

    # MUUTETTU NIMI: testaa_tietokanta -> debug_db
    @app_commands.command(name="debug_db", description="🗄️ Tarkista tietokannan raakadata")
    @app_commands.checks.has_permissions(administrator=True)
    async def debug_db(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
            if config:
                await interaction.followup.send(f"✅ Data löytyi: `{config}`", ephemeral=True)
            else:
                await interaction.followup.send("⚠️ Ei asetuksia tälle palvelimelle.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Testaus(bot))
