import discord
from discord import app_commands
from discord.ext import commands

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        if not self.bot.ai:
            return await interaction.followup.send("❌ AI ei ole toiminnassa.")

        try:
            # Käytetään suoraan asynkronista metodia
            response = await self.bot.ai.generate_content_async(kysymys)
            
            if response.text:
                vastaus = response.text[:1900] + "..." if len(response.text) > 1900 else response.text
                embed = discord.Embed(title="🤖 AI vastaa", description=vastaus, color=0x3498db)
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send("⚠️ AI palautti tyhjän vastauksen.")

        except Exception as e:
            print(f"AI VIRHE: {e}")
            await interaction.followup.send(f"❌ Virhe: {str(e)[:100]}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
