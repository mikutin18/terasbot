import discord
from discord.ext import commands
from discord import app_commands
import sys
import os
import asyncio

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="aseta_striimaajarooli", description="🎨 Valitse rooli, joka annetaan livenä oleville")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_streamer_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"live_role_id": str(rooli.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Live-rooli asetettu: **{rooli.name}**", ephemeral=True)

    @app_commands.command(name="synkkaa", description="🔄 Päivitä komennot manuaalisesti")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään...", ephemeral=True)
        await asyncio.sleep(1)
        os.execv(sys.executable, ['python'] + sys.argv)
