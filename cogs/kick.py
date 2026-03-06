import discord
from discord import app_commands
from discord.ext import commands

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kick_lisaa", description="➕ Lisää Kick-kanava seurantaan")
    async def kick_add(self, interaction: discord.Interaction, kanava: str):
        await interaction.response.send_message(f"✅ Kick-kanava {kanava} lisätty.")

    @app_commands.command(name="kick_lista", description="📜 Näytä seurattavat Kick-kanavat")
    async def kick_list(self, interaction: discord.Interaction):
        await interaction.response.send_message("📺 Seurattavat Kick-kanavat: (Tyhjä)")

    @app_commands.command(name="kick_poista", description="➖ Poista Kick-kanava seurannasta")
    async def kick_remove(self, interaction: discord.Interaction, kanava: str):
        await interaction.response.send_message(f"✅ Kanava {kanava} poistettu.")

    @app_commands.command(name="kick_tyhjenna", description="🗑️ Tyhjennä Kick-lista")
    async def kick_clear(self, interaction: discord.Interaction):
        await interaction.response.send_message("🗑️ Kick-lista tyhjennetty.")

async def setup(bot):
    await bot.add_cog(Kick(bot))
