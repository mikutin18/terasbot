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
            title="🦾 TeräsBot - Hallintapaneeli", 
            description="Käytössä on nyt kaikki **44 komentoa** ja erilliset kanavat.",
            color=0x2d55ff
        )
        embed.add_field(name="⚙️ Uudet asetukset", value="`/aseta_kysymyskanava`\n`/aseta_tervetulokanava`\n`/aseta_lokikanava`\n`/aseta_twitchkanava`", inline=False)
        embed.add_field(name="🛠️ Huolto", value="`/synkkaa` (Aja tämä nyt!)\n`/restart`", inline=False)
        embed.set_footer(text="TeräsBot v2.0")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_kysymyskanava", description="❓ Valitse kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_kysymys(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"question_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Päivän kysymykset ohjattu: {kanava.mention}")

    @app_commands.command(name="aseta_tervetulokanava", description="👋 Valitse kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_tervetulo(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetuloviestit ohjattu: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava", description="📝 Valitse kanava lokeille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_loki(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"log_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Lokit ohjattu: {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava", description="📺 Valitse kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_striimi(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimi-ilmoitukset ohjattu: {kanava.mention}")

    @app_commands.command(name="synkkaa", description="🔄 Pakota kaikkien 44 komennon päivitys")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync_all(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            # Tyhjennetään ensin puu ja synkronoidaan uudestaan
            self.bot.tree.clear_commands(guild=None)
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ **BINGO!** {len(synced)} komentoa rekisteröity onnistuneesti!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def reboot(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään Railway-konttia uudelleen...")
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
