import discord
from discord import app_commands
from discord.ext import commands
import traceback
import sys
import time
import datetime
import platform
import psutil

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()
        self.bot.tree.on_error = self.on_app_command_error

    # --- KORJATTU VIRHEVAHTI ---
    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        # Jos komentoa ei löydy, interaction.command on None
        command_name = interaction.command.name if interaction.command else "Tuntematon komento"
        
        if isinstance(error, app_commands.CommandNotFound):
            return await interaction.response.send_message(f"❓ Komentoa `/{command_name}` ei löytynyt. Kokeile synkronoida komennot.", ephemeral=True)

        if isinstance(error, app_commands.MissingPermissions):
            return await interaction.response.send_message(f"🚫 Ei oikeuksia!", ephemeral=True)

        error_type, error_value, error_traceback = sys.exc_info()
        full_error = "".join(traceback.format_exception(error_type, error_value, error_traceback))

        print(f"❌ VIRHE KOMENNOSSA {command_name}:\n{full_error}")

        # HUOM: Vaihda tähän se oma kanava-ID
        log_channel_id = 123456789012345678  
        log_channel = self.bot.get_channel(log_channel_id)

        if log_channel:
            embed = discord.Embed(title="⚠️ Koodivirhe havaittu!", color=discord.Color.red())
            embed.add_field(name="Komento", value=f"`/{command_name}`", inline=True)
            short_error = (full_error[:1000] + "...") if len(full_error) > 1000 else full_error
            embed.add_field(name="Loki", value=f"```py\n{short_error}\n```", inline=False)
            await log_channel.send(embed=embed)

        # Vastataan käyttäjälle
        try:
            msg = f"Sori! `/{command_name}` aiheutti virheen. 🛠️"
            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)
        except:
            pass

    # --- LISÄTTY SYNC-KOMENTO ---
    @app_commands.command(name="sync", description="🔄 Synkronoi slash-komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            # Synkronoidaan globaalisti
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa globaalisti!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Synkronointivirhe: {e}", ephemeral=True)

    # --- MUUT KOMENNOT (Ping, Stats jne.) ---
    @app_commands.command(name="ping", description="⚡ Vasteajat")
    async def ping(self, interaction: discord.Interaction):
        bot_latency = round(self.bot.latency * 1000)
        embed = discord.Embed(title="🏓 Pong!", description=f"Viive: {bot_latency}ms", color=discord.Color.green())
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Admin(bot))
