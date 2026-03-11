import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002 # ⚠️ OMA ID TÄHÄN

    # --- STATUS ---
    @app_commands.command(name="ping", description="🏓 Tarkista viive")
    async def ping(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🏓 Pong! Viive: {round(self.bot.latency * 1000)}ms", ephemeral=True)

    @app_commands.command(name="statsit", description="📊 Botin tekniset tiedot")
    async def statsit(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id: return
        p = len(self.bot.guilds)
        k = sum(g.member_count for g in self.bot.guilds)
        await interaction.response.send_message(f"📊 **TeräsBot Stats:**\nPalvelimia: {p}\nKäyttäjiä: {k}", ephemeral=True)

    # --- HALLINTA ---
    @app_commands.command(name="reboot", description="🔌 Käynnistä botti uudelleen")
    async def reboot(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id: return
        await interaction.response.send_message("🚀 Käynnistetään uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="palvelimet", description="📜 Listaa palvelimet")
    async def palvelimet(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id: return
        lista = "\n".join([f"• {g.name} ({g.id})" for g in self.bot.guilds])
        await interaction.response.send_message(f"**Palvelimet:**\n{lista[:1900]}", ephemeral=True)

    @app_commands.command(name="broadcast", description="📢 Viesti kaikille palvelimille")
    async def broadcast(self, interaction: discord.Interaction, viesti: str):
        if interaction.user.id != self.owner_id: return
        await interaction.response.send_message("Lähetetään...", ephemeral=True)
        for g in self.bot.guilds:
            c = g.system_channel or next((x for x in g.text_channels if x.permissions_for(g.me).send_messages), None)
            if c: await c.send(f"📢 **TIEDOTE:**\n{viesti}")

async def setup(bot):
    await bot.add_cog(Admin(bot))
