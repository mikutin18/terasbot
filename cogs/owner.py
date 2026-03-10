import discord
from discord import app_commands
from discord.ext import commands

class Owner(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 1467498145041744165 # Sinun ID

    @app_commands.command(name="broadcast", description="📢 Lähetä viesti kaikille palvelimille")
    async def broadcast(self, interaction: discord.Interaction, viesti: str):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Vain kehittäjä voi käyttää tätä.", ephemeral=True)
        
        await interaction.response.send_message("🚀 Lähetetään viestiä...", ephemeral=True)
        for guild in self.bot.guilds:
            for channel in guild.text_channels:
                try:
                    await channel.send(f"**📢 TIEDOTE KEHITTÄJÄLTÄ:**\n{viesti}")
                    break
                except: continue

    @app_commands.command(name="statsit", description="📊 Botin tekniset tilastot")
    async def stats(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        embed = discord.Embed(title="📊 Tekninen tila", color=0x34495e)
        embed.add_field(name="Palvelimet", value=len(self.bot.guilds))
        embed.add_field(name="Käyttäjät", value=sum(g.member_count for g in self.bot.guilds))
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="blacklist_lisaa", description="🚫 Estä käyttäjän pääsy AI-toimintoihin")
    async def blacklist(self, interaction: discord.Interaction, kayttaja: discord.Member):
        if interaction.user.id != self.owner_id: return
        await self.bot.db["blacklist"].update_one({"user_id": kayttaja.id}, {"$set": {"blocked": True}}, upsert=True)
        await interaction.response.send_message(f"✅ {kayttaja.display_name} on nyt estolistalla.", ephemeral=True)

    @app_commands.command(name="leave_guild", description="🚪 Poista botti palvelimelta ID:llä")
    async def leave(self, interaction: discord.Interaction, guild_id: str):
        if interaction.user.id != self.owner_id: return
        guild = self.bot.get_guild(int(guild_id))
        if guild:
            await guild.leave()
            await interaction.response.send_message(f"✅ Poistuttu: {guild.name}")
        else:
            await interaction.response.send_message("❌ Palvelinta ei löydy.")

async def setup(bot):
    await bot.add_cog(Owner(bot))
