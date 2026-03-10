import discord
from discord import app_commands
from discord.ext import commands, tasks
import os
from datetime import datetime

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käynnistetään looppi
        self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    @tasks.loop(hours=1)
    async def daily_loop(self):
        pass

    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava päivän kysymyksille")
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Vain admineille.", ephemeral=True)
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"daily_q_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
