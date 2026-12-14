import discord
from discord.ext import commands
from discord import app_commands
import traceback

class ErrorHandler(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        bot.tree.on_error = self.on_app_command_error

    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingPermissions):
            return await interaction.response.send_message("❌ Sinulla ei ole oikeuksia tähän toimintoon.", ephemeral=True)
        elif isinstance(error, app_commands.CommandNotFound):
            return await interaction.response.send_message("❌ Komentoa ei löytynyt.", ephemeral=True)
        else:
            print(f"❌ Virhe komennossa {interaction.command.name if interaction.command else 'tuntematon'}:")
            traceback.print_exception(type(error), error, error.__traceback__)
            
            error_msg = "❌ Tapahtui odottamaton virhe."
            if interaction.response.is_done():
                await interaction.followup.send(error_msg, ephemeral=True)
            else:
                await interaction.response.send_message(error_msg, ephemeral=True)

async def setup(bot: commands.Bot):
    await bot.add_cog(ErrorHandler(bot))