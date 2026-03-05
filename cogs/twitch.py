import discord
from discord import app_commands
from discord.ext import commands

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="twitch_lisaa", description="💜 Lisää Twitch-kanava seurantaan")
    async def t_add(self, interaction: discord.Interaction, kayttaja: str):
        await interaction.response.send_message(f"💜 Lisätty {kayttaja} seurantaan.")

    @app_commands.command(name="twitch_poista", description="❌ Poista Twitch-kanava seurannasta")
    async def t_remove(self, interaction: discord.Interaction, kayttaja: str):
        await interaction.response.send_message(f"❌ Poistettu {kayttaja} seurannasta.")

    @app_commands.command(name="twitch_lista", description="📜 Näytä seurattavat Twitch-kanavat")
    async def t_list(self, interaction: discord.Interaction):
        await interaction.response.send_message("📜 Seurattavat kanavat: (Lista tyhjä)")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
