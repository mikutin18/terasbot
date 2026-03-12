import discord
from discord import app_commands
from discord.ext import commands
import psutil
import time
import datetime
import sys

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002

    @app_commands.command(name="restart", description="🔄 Käynnistä botti uudelleen")
    async def restart(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id: return
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        if self.bot.db:
            await self.bot.db.restart_info.update_one(
                {"_id": "last_restart"},
                {"$set": {"channel_id": interaction.channel_id, "status": "restarting"}},
                upsert=True
            )
        sys.exit()

    @app_commands.command(name="reload", description="🔄 Päivitä moduuli")
    async def reload(self, interaction: discord.Interaction, moduuli: str):
        if interaction.user.id != self.owner_id: return
        await self.bot.reload_extension(f"cogs.{moduuli}")
        await interaction.response.send_message(f"✅ `{moduuli}` päivitetty.", ephemeral=True)

    @app_commands.command(name="broadcast", description="📢 Viesti kaikille palvelimille")
    async def broadcast(self, interaction: discord.Interaction, viesti: str):
        if interaction.user.id != self.owner_id: return
        await interaction.response.defer(ephemeral=True)
        count = 0
        embed = discord.Embed(title="📢 Ilmoitus", description=viesti, color=0xffd700)
        for guild in self.bot.guilds:
            ch = guild.system_channel or next((x for x in guild.text_channels if x.permissions_for(guild.me).send_messages), None)
            if ch:
                await ch.send(embed=embed)
                count += 1
        await interaction.followup.send(f"✅ Lähetetty {count} palvelimelle.")

    @app_commands.command(name="stats", description="📊 Botin tila")
    async def stats(self, interaction: discord.Interaction):
        muisti = round(psutil.Process().memory_info().rss / 1024 / 1024, 2)
        await interaction.response.send_message(f"📊 RAM: `{muisti}MB` | Latency: `{round(self.bot.latency*1000)}ms`", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
