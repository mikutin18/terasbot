import discord
from discord import app_commands
from discord.ext import commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="sync", description="🔄 Synkronoi komennot")
    @app_commands.describe(scope="Kaikki (global) vai vain tämä palvelin (guild)")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync_cmd(self, interaction: discord.Interaction, scope: str = "guild"):
        await interaction.response.defer(ephemeral=True)
        try:
            if scope == "global":
                await self.bot.tree.sync()
                await interaction.followup.send("🌐 Globaali synkronointi aloitettu (voi kestää hetken).")
            else:
                await self.bot.tree.sync(guild=interaction.guild)
                await interaction.followup.send(f"⚡ Synkronoitu palvelimelle: {interaction.guild.name}")
        except Exception as e:
            await interaction.followup.send(f"❌ Synkronointivirhe: {e}")

async def setup(bot):
    await bot.add_cog(Admin(bot))
