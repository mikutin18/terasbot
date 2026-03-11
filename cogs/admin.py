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
        # Asetetaan virhekäsittelijä
        self.bot.tree.on_error = self.on_app_command_error

    # --- VIRHEVAHTI (ERROR HANDLER) ---
    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        # Tarkistetaan onko kyseessä komento vai jokin muu (estää NoneType-virheen)
        command_name = interaction.command.name if interaction.command else "Tuntematon"
        
        if isinstance(error, app_commands.CommandNotFound):
            return # Ohitetaan jos komentoa ei löydy (estää spämmin lokiin)

        if isinstance(error, app_commands.MissingPermissions):
            return await interaction.response.send_message(f"🚫 Sinulla ei ole oikeuksia käyttää komentoa `/{command_name}`.", ephemeral=True)

        if isinstance(error, app_commands.CommandOnCooldown):
            return await interaction.response.send_message(f"⏳ Komento on jäähtymässä. Odota {error.retry_after:.1f}s.", ephemeral=True)

        # Kerätään virhetiedot
        error_type, error_value, error_traceback = sys.exc_info()
        full_error = "".join(traceback.format_exception(error_type, error_value, error_traceback))
        
        print(f"❌ VIRHE KOMENNOSSA /{command_name}:\n{full_error}")

        # LÄHETETÄÄN LOKI DISCORDIIN (Vaihda tähän oma kanava-ID!)
        log_channel_id = 123456789012345678  
        log_channel = self.bot.get_channel(log_channel_id)

        if log_channel:
            embed = discord.Embed(title="⚠️ Järjestelmävirhe", color=discord.Color.red(), timestamp=discord.utils.utcnow())
            embed.add_field(name="Komento", value=f"`/{command_name}`", inline=True)
            embed.add_field(name="Käyttäjä", value=f"{interaction.user.name}", inline=True)
            short_error = (full_error[:1000] + "...") if len(full_error) > 1000 else full_error
            embed.add_field(name="Loki", value=f"```py\n{short_error}\n```", inline=False)
            await log_channel.send(embed=embed)

        # Vastaus käyttäjälle
        try:
            msg = f"Sori! `/{command_name}` aiheutti virheen. Kehittäjälle on ilmoitettu. 🛠️"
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
        
        # Tietokantaviive
        start_db = time.time()
        if hasattr(self.bot, 'db') and self.bot.db:
            await self.bot.db.command("ping")
            db_latency = f"{round((time.time() - start_db) * 1000)} ms"
        else:
            db_latency = "Ei yhteyttä"

        embed = discord.Embed(title="🏓 Pong!", color=discord.Color.green())
        embed.add_field(name="Botti", value=f"```yaml\n{bot_latency} ms\n```", inline=True)
        embed.add_field(name="Tietokanta", value=f"```yaml\n{db_latency}\n```", inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="stats", description="📊 Järjestelmän tila")
    @app_commands.checks.has_permissions(administrator=True)
    async def stats(self, interaction: discord.Interaction):
        uptime = str(datetime.timedelta(seconds=int(time.time() - self.start_time)))
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        
        embed = discord.Embed(title="🤖 TeräsBot Status", color=discord.Color.blue())
        embed.add_field(name="Uptime", value=f"```\n{uptime}\n```", inline=True)
        embed.add_field(name="Palvelimet", value=f"```\n{len(self.bot.guilds)}\n```", inline=True)
        embed.add_field(name="CPU / RAM", value=f"```\n{cpu}% / {ram}%\n```", inline=False)
        embed.set_footer(text=f"Python {platform.python_version()}")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="sync", description="🔄 Synkronoi komennot (Käytä jos komennot eivät näy)")
    @app_commands.describe(tyyppi="Valitse synkronointitapa")
    @app_commands.choices(tyyppi=[
        app_commands.Choice(name="Tämä palvelin (Nopea)", value="guild"),
        app_commands.Choice(name="Globaali (Kaikki palvelimet)", value="global"),
        app_commands.Choice(name="Tyhjennä ja synkronoi", value="clear")
    ])
    @app_commands.checks.has_permissions(administrator=True)
    async def sync(self, interaction: discord.Interaction, tyyppi: str = "guild"):
        await interaction.response.defer(ephemeral=True)
        
        try:
            if tyyppi == "guild":
                self.bot.tree.copy_global_to(guild=interaction.guild)
                synced = await self.bot.tree.sync(guild=interaction.guild)
                tulos = f"Synkronoitu {len(synced)} komentoa tälle palvelimelle."
            elif tyyppi == "global":
                synced = await self.bot.tree.sync()
                tulos = f"Synkronoitu {len(synced)} komentoa globaalisti!"
            elif tyyppi == "clear":
                self.bot.tree.clear_commands(guild=interaction.guild)
                await self.bot.tree.sync(guild=interaction.guild)
                await self.bot.tree.sync()
                tulos = "Kaikki komennot puhdistettu ja synkronoitu uudelleen."

            await interaction.followup.send(f"✅ {tulos}", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="testi_virhe", description="⚠️ Testaa virhevahtia")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_error(self, interaction: discord.Interaction):
        await interaction.response.send_message("Laukaistaan testi-virhe...")
        return 1 / 0

async def setup(bot):
    await bot.add_cog(Admin(bot))
