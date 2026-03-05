import discord
from discord import app_commands
from discord.ext import commands

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kick_lisaa", description="💚 Lisää Kick-kanava seurantaan")
    async def k_add(self, interaction: discord.Interaction, kayttaja: str):
        await interaction.response.send_message(f"💚 Lisätty {kayttaja} seurantaan.")

    @app_commands.command(name="kick_poista", description="❌ Poista Kick-kanava seurannasta")
    async def k_remove(self, interaction: discord.Interaction, kayttaja: str):
        await interaction.response.send_message(f"❌ Poistettu {kayttaja} seurannasta.")

    @app_commands.command(name="kick_lista", description="📜 Näytä seurattavat Kick-kanavat")
    async def k_list(self, interaction: discord.Interaction):
        await interaction.response.send_message("📜 Seurattavat kanavat: (Lista tyhjä)")

async def setup(bot):
    await bot.add_cog(Kick(bot))
