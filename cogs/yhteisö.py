import discord
from discord.ext import commands, tasks
from discord import app_commands
import random

class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ehdota", description="💡 Lähetä ehdotus yhteisölle")
    async def ehdota(self, interaction: discord.Interaction, ehdotus: str):
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        channel_id = conf.get("suggest_channel_id") if conf else None
        
        if not channel_id:
            return await interaction.response.send_message("❌ Ehdotuskanavaa ei ole asetettu!", ephemeral=True)

        kanava = interaction.guild.get_channel(int(channel_id))
        if kanava:
            embed = discord.Embed(title="💡 Uusi ehdotus!", description=ehdotus, color=discord.Color.gold())
            embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
            msg = await kanava.send(embed=embed)
            await msg.add_reaction("👍")
            await msg.add_reaction("👎")
            await interaction.response.send_message("✅ Ehdotus lähetetty!", ephemeral=True)

    @app_commands.command(name="kysy_nyt", description="❓ Lähetä satunnainen kysymys heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def kysy_nyt(self, interaction: discord.Interaction):
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        channel_id = conf.get("question_channel_id") if conf else None
        
        if not channel_id:
            return await interaction.response.send_message("❌ Kanavaa ei ole asetettu!", ephemeral=True)

        kanava = interaction.guild.get_channel(int(channel_id))
        if kanava:
            await kanava.send("❓ **Päivän kysymys tulossa pian!**")
            await interaction.response.send_message("✅ Kysymys lähetetty!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
