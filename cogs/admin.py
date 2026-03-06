import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # MUUTETTU: ohje -> bot_ohje (varmistaa ettei ole ristiriitaa)
    @app_commands.command(name="bot_ohje", description="📖 Näytä listaus kaikista 44 komennosta")
    async def help_command(self, interaction: discord.Interaction):
        await interaction.response.send_message("Botti on aktiivinen ja kaikki 44 komentoa on rekisteröity!")

    @app_commands.command(name="aseta_kysymyskanava", description="❓ Valitse kanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_kysymys(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"question_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_tervetulokanava", description="👋 Valitse kanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_tervetulo(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava", description="📝 Valitse kanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_loki(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"log_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava", description="📺 Valitse kanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_striimi(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    # MUUTETTU: synkkaa -> force_sync
    @app_commands.command(name="force_sync", description="🔄 Pakota kaikkien 44 komennon päivitys")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync_all(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            # Tyhjennetään palvelinkohtaiset ja synkronoidaan globaalit
            self.bot.tree.clear_commands(guild=interaction.guild)
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ **LUKEMA:** {len(synced)} komentoa synkronoitu!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

    @app_commands.command(name="bot_restart", description="🔌 Käynnistä uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def reboot(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Restart...")
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
