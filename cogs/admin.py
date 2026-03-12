import discord
from discord import app_commands
from discord.ext import commands
import time
import datetime
import platform
import psutil
import traceback
import sys

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()
        # Asetetaan virhekäsittelijä koko botin puulle
        self.bot.tree.on_error = self.on_app_command_error

    # --- VIRHEVAHTI (ESTÄÄ NONE-TYYPIN VIRHEET) ---
    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        # Haetaan komennon nimi turvallisesti
        command_name = interaction.command.name if interaction.command else "Tuntematon"
        
        if isinstance(error, app_commands.CommandNotFound):
            return 

        if isinstance(error, app_commands.MissingPermissions):
            return await interaction.response.send_message(f"🚫 Sinulla ei ole oikeuksia komentoon `/{command_name}`.", ephemeral=True)

        # Kerätään virhetiedot lokia varten
        error_type, error_value, error_traceback = sys.exc_info()
        full_error = "".join(traceback.format_exception(error_type, error_value, error_traceback))
        
        print(f"❌ VIRHE KOMENNOSSA /{command_name}:\n{full_error}")

        # Vastaus käyttäjälle (defer-tarkistuksella)
        try:
            msg = f"Sori! `/{command_name}` aiheutti virheen. Kehittäjälle on ilmoitettu. 🛠️"
            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)
        except:
            pass

    # --- PING KOMENTO ---
    @app_commands.command(name="ping", description="⚡ Tarkista botin vasteaika")
    async def ping(self, interaction: discord.Interaction):
        bot_latency = round(self.bot.latency * 1000)
        
        embed = discord.Embed(title="🏓 Pong!", color=discord.Color.green())
        embed.add_field(name="Vasteaika", value=f"```yaml\n{bot_latency} ms\n```", inline=True)
        
        if bot_latency < 100:
            status = "Salamanloistava! ⚡"
        elif bot_latency < 200:
            status = "Hyvä perusvauhti. 👍"
        else:
            status = "Hieman tahmaa... 🐢"
            
        embed.set_footer(text=status)
        await interaction.response.send_message(embed=embed)

    # --- STATUS KOMENTO ---
    @app_commands.command(name="stats", description="📊 Palvelimen ja botin tila")
    @app_commands.checks.has_permissions(administrator=True)
    async def stats(self, interaction: discord.Interaction):
        uptime = str(datetime.timedelta(seconds=int(time.time() - self.start_time)))
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        
        embed = discord.Embed(title="🤖 TeräsBot Status", color=discord.Color.blue())
        embed.add_field(name="Uptime", value=f"```\n{uptime}\n```", inline=True)
        embed.add_field(name="Palvelimet", value=f"```\n{len(self.bot.guilds)}\n```", inline=True)
        embed.add_field(name="Järjestelmä", value=f"
