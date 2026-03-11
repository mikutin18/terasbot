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
        # Rekisteröidään virheen käsittelijä globaalisti slash-komennoille
        self.bot.tree.on_error = self.on_app_command_error

    # --- VIRHEVAHTI (ERROR HANDLER) ---
    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        """Tämä funktio nappaa kaikki slash-komentojen virheet."""
        
        # Estetään virheviesti, jos käyttäjältä puuttuu oikeudet
        if isinstance(error, app_commands.MissingPermissions):
            return await interaction.response.send_message(f"🚫 Ei oikeuksia! (Tarvitset: {', '.join(error.missing_permissions)})", ephemeral=True)
        
        if isinstance(error, app_commands.CommandOnCooldown):
            return await interaction.response.send_message(f"⏳ Komento on jäähtymässä. Odota {error.retry_after:.1f}s.", ephemeral=True)

        # Kootaan virheen tiedot lokia varten
        error_type, error_value, error_traceback = sys.exc_info()
        full_error = "".join(traceback.format_exception(error_type, error_value, error_traceback))

        # Tulostetaan lokiin
        print(f"❌ VIRHE: /{interaction.command.name}\n{full_error}")

        # LÄHETETÄÄN LOKI DISCORDIIN
        # VAIHDA TÄHÄN OMA KANAVA-ID (esim. ylläpitokanava)
        log_channel_id = 1481420677893591221  
        log_channel = self.bot.get_channel(log_channel_id)

        if log_channel:
            embed = discord.Embed(title="⚠️ Koodivirhe havaittu!", color=discord.Color.red(), timestamp=discord.utils.utcnow())
            embed.add_field(name="Komento", value=f"`/{interaction.command.name}`", inline=True)
            embed.add_field(name="Käyttäjä", value=f"{interaction.user.name}", inline=True)
            
            # Rajataan virheviesti Discordin rajoihin
            short_error = (full_error[:1021] + "...") if len(full_error) > 1024 else full_error
            embed.add_field(name="Loki", value=f"```py\n{short_error}\n```", inline=False)
            await log_channel.send(embed=embed)

        # Vastataan käyttäjälle
        try:
            msg = "Sori! Tapahtui virhe. Kehittäjälle on ilmoitettu. 🛠️"
            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)
        except:
            pass

    # --- KOMENNOT ---

    @app_commands.command(name="ping", description="⚡ Tarkista botin ja tietokannan vasteaika")
    async def ping(self, interaction: discord.Interaction):
        bot_latency = round(self.bot.latency * 1000)
        
        # DB Ping
        start_time = time.time()
        if self.bot.db:
            await self.bot.db.command("ping")
            db_latency = round((time.time() - start_time) * 1000)
        else:
            db_latency = "N/A"

        embed = discord.Embed(title="🏓 Pong!", color=discord.Color.green())
        embed.add_field(name="Botti", value=f"```yaml\n{bot_latency} ms\n```", inline=True)
        embed.add_field(name="Tietokanta", value=f"```yaml\n{db_latency} ms\n```", inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="stats", description="📊 Järjestelmän tila")
    @app_commands.checks.has_permissions(administrator=True)
    async def stats(self, interaction: discord.Interaction):
        uptime = str(datetime.timedelta(seconds=int(time.time() - self.start_time)))
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        
        embed = discord.Embed(title="🤖 TeräsBot Status", color=discord.Color.blue())
        embed.add_field(name="Uptime", value=uptime, inline=True)
        embed.add_field(name="Serverit", value=len(self.bot.guilds), inline=True)
        embed.add_field(name="CPU", value=f"{cpu}%", inline=True)
        embed.add_field(name="RAM", value=f"{ram}%", inline=True)
        embed.add_field(name="Python", value=platform.python_version(), inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="puhdista_tuplat", description="🧹 Poistaa tuplakomennot tältä palvelimelta")
    @app_commands.checks.has_permissions(administrator=True)
    async def clear_guild_commands(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        self.bot.tree.clear_commands(guild=interaction.guild)
        await self.bot.tree.sync(guild=interaction.guild)
        await interaction.followup.send("🧹 Palvelinkohtaiset komennot poistettu! Virkistä Discord (Ctrl+R).", ephemeral=True)

    @app_commands.command(name="testi_virhe", description="⚙️ Testaa virhevahtia (vain ylläpito)")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_error(self, interaction: discord.Interaction):
        await interaction.response.send_message("Kaadetaan komento...")
        return 1 / 0  # Tahallinen virhe

async def setup(bot):
    await bot.add_cog(Admin(bot))
