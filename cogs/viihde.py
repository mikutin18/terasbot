import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vitsi", description="🤣 Pyydä tekoälyä kertomaan vitsi")
    async def vitsi(self, interaction: discord.Interaction):
        await interaction.response.defer()
        if not self.bot.ai: return await interaction.followup.send("🤖 AI ei ole käytössä.")

        try:
            response = await asyncio.wait_for(
                asyncio.to_thread(self.bot.ai.models.generate_content, model=self.bot.ai_malli, 
                contents="Kerro lyhyt ja hauska suomenkielinen vitsi."), timeout=10.0
            )
            await interaction.followup.send(f"🤣 **Vitsi:**\n{response.text.strip()}")
        except:
            await interaction.followup.send("⚠️ Vitsi-generaattori petti tällä kertaa.")

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa")
    async def noppa(self, interaction: discord.Interaction):
        tulos = random.randint(1, 6)
        await interaction.response.send_message(f"🎲 Nopan silmäluvuksi tuli: **{tulos}**")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
