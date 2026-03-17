import discord
from discord import app_commands
from discord.ext import commands
import random

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysy", description="Kysy tekoälyltä mitä tahansa")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        if not self.bot.ai:
            return await interaction.followup.send("❌ AI ei ole tällä hetkellä käytettävissä.")
        
        try:
            response = self.bot.ai.models.generate_content(
                model=self.bot.ai_malli, 
                contents=kysymys
            )
            await interaction.followup.send(f"**Kysymys:** {kysymys}\n\n**Vastaus:** {response.text}")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe AI-vastauksessa: {e}")

    @app_commands.command(name="vitsi", description="TeräsBot kertoo vitsin")
    async def vitsi(self, interaction: discord.Interaction):
        await interaction.response.defer()
        prompt = "Kerro lyhyt, hauska ja suomenkielinen vitsi."
        response = self.bot.ai.models.generate_content(model=self.bot.ai_malli, contents=prompt)
        await interaction.followup.send(response.text)

    @app_commands.command(name="noppa", description="Heitä noppaa (1-6)")
    async def noppa(self, interaction: discord.Interaction):
        tulos = random.randint(1, 6)
        await interaction.response.send_message(f"🎲 Heitit noppaa: **{tulos}**")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
