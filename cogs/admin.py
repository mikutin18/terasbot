import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Sinun Discord ID:si
        self.owner_id = 398595888953557002

    # 1. Komentojen synkronointi (TÄRKEIN)
    @app_commands.command(name="synkkaa", description="🔄 Pakota slash-komentojen päivitys (Vain omistaja)")
    async def synkkaa(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa onnistuneesti!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe synkronoinnissa: {e}")

    # 2. Botin uudelleenkäynnistys
    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen (Vain omistaja)")
    async def restart(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        await interaction.response.send_message("🚀 Käynnistetään botti uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

    # 3. Palvelinlistaus
    @app_commands.command(name="palvelimet", description="📊 Näytä missä palvelimilla botti on")
    async def palvelimet(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        guilds = "\n".join([f"- {g.name} ({g.id})" for g in self.bot.guilds])
        embed = discord.Embed(title="Botin palvelimet", description=guilds, color=0x34495e)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # 4. Broadcast (Viesti kaikille palvelimille)
    @app_commands.command(name="broadcast", description="📢 Lähetä viesti kaikille palvelimille")
    async def broadcast(self, interaction: discord.Interaction, viesti: str):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        await interaction.response.send_message("Lähetetään viestiä...", ephemeral=True)
        for guild in self.bot.guilds:
            for channel in guild.text_channels:
                if channel.permissions_for(guild.me).send_messages:
                    try:
                        await channel.send(f"**ILMOITUS:** {viesti}")
                        break 
                    except:
                        continue

async def setup(bot):
    await bot.add_cog(Admin(bot))

