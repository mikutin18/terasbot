import discord
from discord import app_commands
from discord.ext import commands

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kick_lisaa", description="➕ Lisää Kick-kanava seurantaan")
    async def kick_add(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.send_message(f"✅ Kick-kanava **{nimi}** lisätty!", ephemeral=True)

    @app_commands.command(name="kick_lista", description="📜 Näytä seurattavat Kick-kanavat")
    async def kick_list(self, interaction: discord.Interaction):
        await interaction.response.send_message("🟢 Seurattavat Kick-kanavat: (Lista tyhjä)")

    @app_commands.command(name="kick_poista", description="➖ Poista Kick-kanava seurannasta")
    async def kick_remove(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.send_message(f"🗑️ Kick-kanava **{nimi}** poistettu.")

async def setup(bot):
    await bot.add_cog(Kick(bot))
