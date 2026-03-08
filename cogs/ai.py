
import discord
from discord import app_commands
from discord.ext import commands

class AIModuuli(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="aseta_ai_kanava", description="📍 Aseta kanava jatkuvalle AI-keskustelulle")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_ai_chat(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        # Tallentaa kanavan yleistä AI-keskustelua varten
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"ai_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ AI-keskustelukanava asetettu: {kanava.mention}")

async def setup(bot):
    await bot.add_cog(AIModuuli(bot))
