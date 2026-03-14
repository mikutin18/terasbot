import discord
from discord import app_commands
from discord.ext import commands
import os
import psutil
import platform
import datetime

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002

    # --- DIAGNOSTIIKKA (RENDER-YSTÄVÄLLINEN) ---
    @app_commands.command(name="stats", description="📊 Tarkat tekniset tiedot botin tilasta")
    async def stats(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Vain Teräsmies voi käyttää tätä.", ephemeral=True)

        await interaction.response.defer(ephemeral=True)
        
        # Haetaan prosessin tiedot
        process = psutil.Process(os.getpid())
        muisti = process.memory_info().rss / 1024 / 1024  # Muutetaan MB
        uptime = datetime.datetime.now() - self.bot.start_time if hasattr(self.bot, 'start_time') else "Ei tiedossa"
        
        embed = discord.Embed(title="🚀 TeräsBot Diagnostiikka", color=0x34495e)
        embed.add_field(name="Muistinkäyttö", value=f"💾 {muisti:.2f} MB / 512 MB", inline=True)
        embed.add_field(name="Viive (API)", value=f"📡 {round(self.bot.latency * 1000)}ms", inline=True)
        embed.add_field(name="Käyttöjärjestelmä", value=f"🐧 {platform.system()} (Render)", inline=True)
        embed.add_field(name="Uptime", value=f"⏱️ {str(uptime).split('.')[0]}", inline=False)
        embed.add_field(name="Palvelimia", value=f"🏰 {len(self.bot.guilds)}", inline=True)
        embed.add_field(name="Python versio", value=f"🐍 {platform.python_version()}", inline=True)
        
        await interaction.followup.send(embed=embed)

    # --- PALVELINLISTA ---
    @app_commands.command(name="servulista", description="🏰 Listaa kaikki palvelimet, joilla botti on")
    async def servulista(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        guilds = sorted(self.bot.guilds, key=lambda g: g.member_count, reverse=True)
        lista = "\n".join([f"• **{g.name}** ({g.member_count} jäsentä)" for g in guilds[:20]])
        
        embed = discord.Embed(title="🏰 Palvelimet", description=lista or "Ei palvelimia", color=0x9b59b6)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # --- BROADCAST (TIEDOTE KAIKILLE PALVELIMILLE) ---
    @app_commands.command(name="broadcast", description="📢 Lähetä viesti kaikille palvelimille (Lokikanaville)")
    async def broadcast(self, interaction: discord.Interaction, viesti: str):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True)
        lahetetty = 0
        
        for guild in self.bot.guilds:
            config = await self.bot.config_col.find_one({"guild_id": guild.id})
            if config and "log_channel_id" in config:
                channel = guild.get_channel(config["log_channel_id"])
                if channel:
                    try:
                        embed = discord.Embed(title="📢 TeräsBot Tiedote", description=viesti, color=0xe74c3c)
                        embed.set_footer(text="Tämä on globaali ylläpitoviesti.")
                        await channel.send(embed=embed)
                        lahetetty += 1
                    except:
                        continue
        
        await interaction.followup.send(f"✅ Viesti lähetetty {lahetetty} palvelimen lokikanavalle.")

    # --- DATABASE PING ---
    @app_commands.command(name="db_check", description="💾 Tarkista tietokannan vasteaika")
    async def db_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        start = datetime.datetime.now()
        await self.bot.config_col.find_one({"test": "ping"})
        end = datetime.datetime.now()
        kesto = (end - start).total_seconds() * 1000
        
        await interaction.response.send_message(f"💾 MongoDB vasteaika: {kesto:.2f}ms", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
