import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # ⚠️ LAITA TÄHÄN OMA KÄYTTÄJÄ-ID
        self.owner_id = 398595888953557002

    @app_commands.command(name="ping", description="🏓 Tarkista botin viive")
    async def ping(self, interaction: discord.Interaction):
        viive = round(self.bot.latency * 1000)
        await interaction.response.send_message(f"🏓 Pong! Viive: {viive}ms", ephemeral=True)

    @app_commands.command(name="reboot", description="🔌 Käynnistä botti uudelleen")
    async def reboot(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        await interaction.response.send_message("🚀 Käynnistetään uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="synkkaa", description="🔄 Pakota komentojen päivitys")
    async def synkkaa(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa globaalisti!")

    @app_commands.command(name="statsit", description="📊 Botin tekniset tiedot")
    async def stats(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        palvelimet = len(self.bot.guilds)
        kayttajat = sum(g.member_count for g in self.bot.guilds)
        await interaction.response.send_message(f"📊 **TeräsBot Stats:**\nPalvelimia: {palvelimet}\nKäyttäjiä: {kayttajat}", ephemeral=True)

    @app_commands.command(name="reload", description="🔄 Päivitä moduuli")
    async def reload(self, interaction: discord.Interaction, moduuli: str):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        try:
            await self.bot.reload_extension(f"cogs.{moduuli}")
            await interaction.response.send_message(f"✅ Moduuli `{moduuli}` ladattu uudelleen!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))

