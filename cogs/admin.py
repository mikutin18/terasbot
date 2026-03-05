import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista komennoista")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot - Kaikki Komennot", color=0x2d55ff)
        
        embed.add_field(name="🛡️ Moderointi", value="`/vankila`, `/wanted`, `/tyhjenna`, `/jaahy`, `/banni`, `/unban` (6)", inline=False)
        embed.add_field(name="📺 Striimit (Twitch & Kick)", value="`/massatwitch`, `/twitch_lisaa`, `/twitch_lista`, `/twitch_tyhjenna`, `/kick_lista` (5)", inline=False)
        embed.add_field(name="🎲 Viihde & Fun", value="`/noppa`, `/kolikko`, `/rakkausmittari`, `/lause`, `/läpsäise` (5)", inline=False)
        embed.add_field(name="⚙️ Järjestelmä & Hallinta", value="`/synkkaa`, `/restart`, `/tikettipaneeli`, `/tunnustus`, `/kysely` (5)", inline=False)
        embed.add_field(name="🎵 Musiikki", value="`/soita`, `/pysäytä`, `/jono` (3)", inline=False)
        
        embed.set_footer(text="TeräsBot 2026 • Kaikki järjestelmät OK")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="synkkaa", description="🔄 Päivitä botin komennot (Admin)")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync_commands(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ **{len(synced)} komentoa päivitetty!**")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...")
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
