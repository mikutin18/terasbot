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
                # Lähetetään komennot Discordille globaalisti
                synced = await self.bot.tree.sync()
                await interaction.followup.send(
                    f"🌐 **Globaali synkronointi valmis!**\n"
                    f"Rekisteröity **{len(synced)}** komentoa globaalisti.\n"
                    f"*Huom: Muutosten näkyminen kaikilla palvelimilla voi viedä hetken välimuistin takia.*"
                )
            else:
                # Synkronoidaan vain tälle palvelimelle (poistaa tuplat nopeammin)
                synced = await self.bot.tree.sync(guild=interaction.guild)
                await interaction.followup.send(
                    f"⚡ **Palvelinkohtainen synkronointi valmis!**\n"
                    f"Synkronoitu **{len(synced)}** komentoa palvelimelle: `{interaction.guild.name}`"
                )
                
            print(f"✅ Synkronointi suoritettu: {len(synced)} komentoa ({scope})")
            
        except Exception as e:
            await interaction.followup.send(f"❌ **Synkronointi epäonnistui:**\n```{e}```")

async def setup(bot):
    await bot.add_cog(Admin(bot))
