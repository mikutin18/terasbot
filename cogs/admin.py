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
                synced = await self.bot.tree.sync()
                await interaction.followup.send(
                    f"🌐 **Globaali synkronointi valmis!**\n"
                    f"Rekisteröity **{len(synced)}** komentoa globaalisti."
                )
            else:
                synced = await self.bot.tree.sync(guild=interaction.guild)
                await interaction.followup.send(
                    f"⚡ **Palvelinkohtainen synkronointi valmis!**\n"
                    f"Synkronoitu **{len(synced)}** komentoa tälle palvelimelle."
                )
        except Exception as e:
            await interaction.followup.send(f"❌ **Virhe:**\n```{e}```")

    @app_commands.command(name="puhdista_tuplat", description="🧹 Poistaa tuplakomennot tältä palvelimelta")
    @app_commands.checks.has_permissions(administrator=True)
    async def clear_guild_commands(self, interaction: discord.Interaction):
        """Poistaa kaikki guild-kohtaiset komennot, jotta vain globaalit jäävät jäljelle."""
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Tyhjennetään tämän nimenomaisen palvelimen lista
            self.bot.tree.clear_commands(guild=interaction.guild)
            await self.bot.tree.sync(guild=interaction.guild)
            
            await interaction.followup.send(
                "🧹 **Palvelinkohtaiset komennot poistettu!**\n\n"
                "Nyt Discordin pitäisi näyttää vain globaalit komennot.\n"
                "**MUISTA:** Paina `Ctrl + R` (PC) tai käynnistä mobiilisovellus uudelleen nähdäksesi muutokset.",
                ephemeral=True
            )
            print(f"✅ Guild-komennot siivottu palvelimelta: {interaction.guild.name}")
        except Exception as e:
            await interaction.followup.send(f"❌ **Siivous epäonnistui:**\n```{e}```")

async def setup(bot):
    await bot.add_cog(Admin(bot))
