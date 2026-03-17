import discord
from discord import app_commands
from discord.ext import commands

class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="raportoi", description="Lähetä raportti ylläpidolle")
    async def raportoi(self, interaction: discord.Interaction, asia: str):
        # Etsitään lokikanava tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        log_id = config.get("log_channel") if config else None
        
        if log_id:
            channel = self.bot.get_channel(int(log_id))
            embed = discord.Embed(title="🚨 Uusi raportti", description=asia, color=discord.Color.red())
            embed.set_author(name=interaction.user.name, icon_url=interaction.user.display_avatar.url)
            await channel.send(embed=embed)
            await interaction.response.send_message("✅ Raportti lähetetty ylläpidolle.", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Lokikanavaa ei ole asetettu. Käytä `/aseta_lokit` ensin.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
