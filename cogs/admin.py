import discord
from discord.ext import commands
from discord import app_commands
import sys
import os
import asyncio

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- REKISTERÖIDÄÄN PUUTTUVAT ASETUKSET ---

    @app_commands.command(name="aseta_ehdotuskanava", description="💡 Valitse kanava ehdotuksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_suggest(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"suggest_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ehdotukset ohjattu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_kysymyskanava", description="❓ Valitse kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_question(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"question_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset ohjattu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="nollaa_botti", description="⚠️ Tyhjennä palvelimen asetukset")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa_botti(self, interaction: discord.Interaction):
        await self.bot.config_col.delete_one({"guild_id": interaction.guild.id})
        await interaction.response.send_message("✅ Kaikki asetukset nollattu.", ephemeral=True)

    # --- RESTART KORJAUS ---
    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        # TÄRKEÄÄ: Vastataan Discordille ENNEN kuin prosessi tapetaan
        await interaction.response.send_message("🔄 TeräsBot käynnistyy uudelleen... Odota hetki.", ephemeral=True)
        await asyncio.sleep(1) # Annetaan viestin mennä perille
        
        if hasattr(self.bot, 'db_client'):
            self.bot.db_client.close()
        
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
