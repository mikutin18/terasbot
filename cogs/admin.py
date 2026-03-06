import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista 44 komennosta")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🦾 TeräsBot - Ohjekirja", 
            description="Botti on nyt konfiguroitu erillisille kanaville! Käytössä on yhteensä **44 komentoa**.",
            color=0x2d55ff
        )
        embed.add_field(name="🤖 Tekoäly & Tieto", value="`@TeräsBot` (Chat), `tiivistä`, `uutiset`, `sää` ", inline=False)
        embed.add_field(name="📺 Striimit", value="`twitch_lisaa`, `twitch_lista`, `kick_lisaa`, `kick_lista` ", inline=False)
        embed.add_field(name="🛡️ Moderointi", value="`vankila`, `wanted`, `tyhjenna`, `jaahy`, `banni` ", inline=False)
        embed.add_field(name="🎲 Viihde & Yhteisö", value="`ehdota`, `kysy_nyt`, `tunnustus`, `kysely`, `noppa` ", inline=False)
        embed.add_field(name="⚙️ Admin-asetukset", value="`/aseta_kysymyskanava`, `/aseta_tervetulokanava`, `/aseta_lokikanava`, `/aseta_twitchkanava` ", inline=False)
        embed.set_footer(text="TeräsBot 2026 • Kaikki kanavat eritelty")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_kysymyskanava", description="❓ Kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_question(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"question_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Päivän kysymykset asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_tervetulokanava", description="👋 Kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetuloviestit asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava", description="📝 Kanava palvelimen lokeille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_logs(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"log_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Lokit asetettu: {kanava.mention}")

    @app_commands.command(name="synkkaa", description="🔄 Päivitä komennot")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync_commands(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ {len(synced)} komentoa päivitetty!")

async def setup(bot):
    await bot.add_cog(Admin(bot))
