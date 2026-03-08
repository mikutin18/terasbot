import discord
from discord import app_commands
from discord.ext import commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Päivitetty ID:si
        self.owner_id = 398595888953557002 

    # --- JÄRJESTELMÄTYÖKALUT ---

    @app_commands.command(name="force_sync", description="🔄 Pakota kaikkien Slash-komentojen päivitys Discordiin")
    async def sync(self, interaction: discord.Interaction):
        # Tarkistetaan onko käyttäjä admin (sisäinen tarkistus, ei piilota komentoa)
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Tämä vaatii järjestelmänvalvojan oikeudet.", ephemeral=True)
            
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ **LUKEMA:** {len(synced)} komentoa synkronoitu onnistuneesti!")

    @app_commands.command(name="bot_restart", description="🔌 Sammuta botti (Railway käynnistää uudelleen)")
    async def restart(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Vain omistaja voi käynnistää botin uudelleen.", ephemeral=True)
        
        await interaction.response.send_message("🔌 Sammutetaan järjestelmiä...", ephemeral=True)
        os._exit(0)

    @app_commands.command(name="palvelimet", description="🌐 Listaa kaikki botin palvelimet")
    async def list_guilds(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Vain kehittäjälle.", ephemeral=True)

        embed = discord.Embed(title="🌐 TeräsBotin palvelimet", color=0x2d55ff)
        guilds_data = [f"• **{g.name}** (ID: `{g.id}`) - 👥 {g.member_count}" for g in self.bot.guilds]
        
        embed.description = "\n".join(guilds_data)[:4000]
        embed.set_footer(text=f"Yhteensä: {len(self.bot.guilds)} palvelinta")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
