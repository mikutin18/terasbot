import discord
from discord import app_commands
from discord.ext import commands

class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="palaute", description="Lähetä palautetta botin kehittäjille")
    async def palaute(self, interaction: discord.Interaction, viesti: str):
        # Voit muuttaa tämän ID:n omaksesi
        kehittaja_id = (await self.bot.application_info()).owner.id
        kehittaja = await self.bot.fetch_user(kehittaja_id)
        
        embed = discord.Embed(title="Uusi palaute!", description=viesti, color=discord.Color.green())
        embed.set_footer(text=f"Lähettäjä: {interaction.user.name}")
        
        await kehittaja.send(embed=embed)
        await interaction.response.send_message("✅ Kiitos palautteesta! Se on lähetetty kehittäjälle.", ephemeral=True)

    @app_commands.command(name="ping", description="Tarkista botin viive")
    async def ping(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🏓 Pong! Viive: {round(self.bot.latency * 1000)}ms")

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
