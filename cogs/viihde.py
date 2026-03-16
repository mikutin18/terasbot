import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vitsi", description="🤣 AI-vitsi")
    async def vitsi(self, interaction: discord.Interaction):
        await interaction.response.defer()
        if self.bot.ai:
            res = await asyncio.to_thread(self.bot.ai.models.generate_content, model="gemini-1.5-flash", contents="Kerro lyhyt suomi-vitsi.")
            return await interaction.followup.send(f"🤖 {res.text.strip()}")
        await interaction.followup.send("Vitsit loppu.")

    @app_commands.command(name="ennustus", description="🔮 AI-ennustus")
    async def ennustus(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        if self.bot.ai:
            res = await asyncio.to_thread(self.bot.ai.models.generate_content, model="gemini-1.5-flash", contents=f"Ennusta lyhyesti: {kysymys}")
            return await interaction.followup.send(f"🔮 {res.text.strip()}")
        await interaction.followup.send("Pallo on rikki.")

    @app_commands.command(name="rakkausmittari", description="💖 Rakkausmittari")
    async def love(self, interaction: discord.Interaction, kohde: discord.Member):
        p = random.randint(0, 100)
        await interaction.response.send_message(f"💖 {interaction.user.name} + {kohde.name} = **{p}%**")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
