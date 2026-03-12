import discord
from discord import app_commands
from discord.ext import commands
import time
import datetime
import platform
import psutil
import traceback
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()
        self.bot.tree.on_error = self.on_app_command_error

    # -------------------------
    # VIRHEHANDLER
    # -------------------------

    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):

        command_name = interaction.command.name if interaction.command else "tuntematon"

        if isinstance(error, app_commands.MissingPermissions):
            return await interaction.response.send_message(
                f"🚫 Sinulla ei ole oikeuksia komentoon `/{command_name}`.",
                ephemeral=True
            )

        if isinstance(error, app_commands.CommandOnCooldown):
            return await interaction.response.send_message(
                f"⏳ Komento cooldownissa. Yritä uudelleen hetken päästä.",
                ephemeral=True
            )

        # Tulostetaan konsoliin koko virhe
        error_type, error_value, error_traceback = sys.exc_info()
        full_error = "".join(traceback.format_exception(error_type, error_value, error_traceback))

        print(f"\n❌ VIRHE KOMENNOSSA /{command_name}")
        print(full_error)

        try:
            msg = f"⚠️ Komento `/{command_name}` aiheutti virheen. Kehittäjälle on ilmoitettu."

            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)

        except:
            pass


    # -------------------------
    # PING
    # -------------------------

    @app_commands.command(name="ping", description="⚡ Tarkista botin vasteaika")
    async def ping(self, interaction: discord.Interaction):

        latency = round(self.bot.latency * 1000)

        embed = discord.Embed(
            title="🏓 Pong!",
            color=discord.Color.green()
        )

        embed.add_field(
            name="Vasteaika",
            value=f"```yaml\n{latency} ms\n```",
            inline=False
        )

        if latency < 100:
            status = "Salamanloistava ⚡"
        elif latency < 200:
            status = "Hyvä 👍"
        else:
            status = "Hieman tahmaa 🐢"

        embed.set_footer(text=status)

        await interaction.response.send_message(embed=embed)


    # -------------------------
    # STATS
    # -------------------------

    @app_commands.command(name="stats", description="📊 Botin tila")
    @app_commands.checks.has_permissions(administrator=True)
    async def stats(self, interaction: discord.Interaction):

        uptime = str(datetime.timedelta(seconds=int(time.time() - self.start_time)))
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent

        embed = discord.Embed(
            title="🤖 TeräsBot Status",
            color=discord.Color.blue()
        )

        embed.add_field(
            name="Uptime",
            value=f"```\n{uptime}\n```",
            inline=True
        )

        embed.add_field(
            name="Palvelimet",
            value=f"```\n{len(self.bot.guilds)}\n```",
            inline=True
        )

        embed.add_field(
            name="Järjestelmä",
            value=f"```\nCPU: {cpu}%\nRAM: {ram}%\nPython: {platform.python_version()}\n```",
            inline=False
        )

        await interaction.response.send_message(embed=embed)


    # -------------------------
    # SYNC
    # -------------------------

    @app_commands.command(name="sync", description="🔄 Synkkaa slash komennot")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync(self, interaction: discord.Interaction):

        await interaction.response.defer(ephemeral=True)

        synced = await self.bot.tree.sync()

        await interaction.followup.send(
            f"✅ Synkattu {len(synced)} slash komentoa.",
            ephemeral=True
        )


    # -------------------------
    # RESTART
    # -------------------------

    @app_commands.command(name="restart", description="🔁 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):

        await interaction.response.send_message(
            "🔁 Botti käynnistyy uudelleen...",
            ephemeral=True
        )

        os.execv(sys.executable, ['python'] + sys.argv)


    # -------------------------
    # SHUTDOWN
    # -------------------------

    @app_commands.command(name="shutdown", description="🛑 Sammuta botti")
    @app_commands.checks.has_permissions(administrator=True)
    async def shutdown(self, interaction: discord.Interaction):

        await interaction.response.send_message(
            "🛑 Botti sammutetaan...",
            ephemeral=True
        )

        await self.bot.close()


async def setup(bot):
    await bot.add_cog(Admin(bot))
