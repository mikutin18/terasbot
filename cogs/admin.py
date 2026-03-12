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
        # Asetetaan globaali virhekäsittelijä tree-komennoille
        self.bot.tree.on_error = self.on_app_command_error

    # -------------------------
    # VIRHEHANDLER (Global Slash Command Error Handler)
    # -------------------------

    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        # Jos komentoa ei löydy tai se on jo käsitelty
        command_name = interaction.command.name if interaction.command else "tuntematon"

        if isinstance(error, app_commands.MissingPermissions):
            return await interaction.response.send_message(
                f"🚫 Sinulla ei ole vaadittuja oikeuksia komentoon `/{command_name}`.",
                ephemeral=True
            )

        if isinstance(error, app_commands.CommandOnCooldown):
            return await interaction.response.send_message(
                f"⏳ Komento on jäähtymässä. Odota vielä {error.retry_after:.1f} sekuntia.",
                ephemeral=True
            )

        # Tulostetaan konsoliin tarkka traceback kehittäjää varten
        print(f"\n❌ VIRHE KOMENNOSSA: /{command_name}")
        traceback.print_exception(type(error), error, error.__traceback__)

        # Ilmoitetaan käyttäjälle
        msg = f"⚠️ Komento `/{command_name}` aiheutti odottamattoman virheen."
        
        try:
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
        
        if latency < 100:
            color = discord.Color.green()
            status = "Salamanloistava ⚡"
        elif latency < 200:
            color = discord.Color.gold()
            status = "Hyvä 👍"
        else:
            color = discord.Color.red()
            status = "Hieman tahmaa 🐢"

        embed = discord.Embed(title="🏓 Pong!", color=color)
        embed.add_field(name="Viive (Latency)", value=f"```yaml\n{latency} ms\n```")
        embed.set_footer(text=f"Tila: {status}")

        await interaction.response.send_message(embed=embed)

    # -------------------------
    # STATS
    # -------------------------

    @app_commands.command(name="stats", description="📊 Botin tekninen tila")
    @app_commands.checks.has_permissions(administrator=True)
    async def stats(self, interaction: discord.Interaction):
        uptime_diff = int(time.time() - self.start_time)
        uptime = str(datetime.timedelta(seconds=uptime_diff))
        
        process = psutil.Process(os.getpid())
        ram_usage = process.memory_info().rss / 1024 / 1024  # Muutetaan MB:ksi
        cpu_usage = psutil.cpu_percent()

        embed = discord.Embed(title="🤖 TeräsBot - Järjestelmätiedot", color=discord.Color.blue())
        embed.add_field(name="🕒 Uptime", value=f"`{uptime}`", inline=True)
        embed.add_field(name="🏠 Palvelimet", value=f"`{len(self.bot.guilds)}`", inline=True)
        embed.add_field(name="💾 Muistinkäyttö", value=f"`{ram_usage:.2f} MB`", inline=True)
        
        sys_info = (
            f"**OS:** `{platform.system()} {platform.release()}`\n"
            f"**Python:** `{platform.python_version()}`\n"
            f"**CPU:** `{cpu_usage}%`"
        )
        embed.add_field(name="💻 Alusta", value=sys_info, inline=False)
        
        await interaction.response.send_message(embed=embed)

    # -------------------------
    # SYNC
    # -------------------------

    @app_commands.command(name="sync", description="🔄 Päivitä slash-komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu `{len(synced)}` komentoa globaalisti.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Synkronointivirhe: {e}", ephemeral=True)

    # -------------------------
    # RESTART & SHUTDOWN
    # -------------------------

    @app_commands.command(name="restart", description="🔁 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔁 Käynnistetään prosessi uudelleen...", ephemeral=True)
        # Suljetaan botti siististi ennen uudelleenkäynnistystä
        await self.bot.close()
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="shutdown", description="🛑 Sammuta botti kokonaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def shutdown(self, interaction: discord.Interaction):
        await interaction.response.send_message("🛑 Botti sammutetaan. Nähdään!", ephemeral=True)
        await self.bot.close()

async def setup(bot):
    await bot.add_cog(Admin(bot))
