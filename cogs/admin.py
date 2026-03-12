import discord
from discord import app_commands
from discord.ext import commands
import psutil
import time
import datetime

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time() # Tallennetaan käynnistysaika

    @app_commands.command(name="ping", description="🏓 Tarkista botin viive")
    async def ping(self, interaction: discord.Interaction):
        viive = round(self.bot.latency * 1000)
        await interaction.response.send_message(f"🏓 Pong! Viive: **{viive}ms**", ephemeral=True)

    @app_commands.command(name="stats", description="📊 Botin tekniset tiedot (Vain ylläpito)")
    async def stats(self, interaction: discord.Interaction):
        # Lasketaan uptime
        uptime_seconds = int(time.time() - self.start_time)
        uptime = str(datetime.timedelta(seconds=uptime_seconds))
        
        # Haetaan järjestelmätiedot
        prosessi = psutil.Process()
        muisti_mb = round(prosessi.memory_info().rss / 1024 / 1024, 2)
        cpu_kaytto = psutil.cpu_percent()

        embed = discord.Embed(title="⚙️ TeräsBot - Järjestelmän tila", color=0x34495e)
        embed.add_field(name="🚀 Uptime", value=f"`{uptime}`", inline=True)
        embed.add_field(name="📶 Viive", value=f"`{round(self.bot.latency * 1000)}ms`", inline=True)
        embed.add_field(name="💾 Muistin käyttö", value=f"`{muisti_mb} MB`", inline=True)
        embed.add_field(name="🖥️ CPU", value=f"`{cpu_kaytto}%`", inline=True)
        embed.add_field(name="🌍 Palvelimet", value=f"`{len(self.bot.guilds)}`", inline=True)
        embed.add_field(name="👥 Käyttäjät", value=f"`{sum(g.member_count for g in self.bot.guilds)}`", inline=True)
        
        embed.set_footer(text="TeräsBot Hallintapaneeli")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="sync", description="🔄 Synkronoi slash-komennot (Vain omistaja)")
    async def sync(self, interaction: discord.Interaction):
        # Vain botin omistaja voi käyttää tätä
        if interaction.user.id != 398595888953557002:
            return await interaction.response.send_message("❌ Vain Teräsmies voi käyttää tätä.", ephemeral=True)
            
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu **{len(synced)}** komentoa globaalisti.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe synkronoinnissa: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
