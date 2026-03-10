import discord
from discord import app_commands
from discord.ext import commands
import os
import random
import aiohttp

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.api_key = os.getenv("GEMINI_API_KEY")

    async def hanki_ai_vastaus(self, prompt):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
        headers = {'Content-Type': 'application/json'}
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['candidates'][0]['content']['parts'][0]['text']
        except: 
            return None

    @app_commands.command(name="vitsi", description="🤣 TeräsBotin AI-vitsi")
    async def kerro_vitsi(self, interaction: discord.Interaction):
        await interaction.response.defer()
        prompt = "Kerro lyhyt ja hauska suomenkielinen vitsi."
        vastaus = await self.hanki_ai_vastaus(prompt)
        await interaction.followup.send(vastaus or "Vitsivarasto on tyhjä!")

    @app_commands.command(name="ennustus", description="🔮 AI-ennustus tulevaisuudesta")
    async def ennusta(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        prompt = f"Käyttäjä kysyi: '{kysymys}'. Anna lyhyt humoristinen ennustus suomeksi."
        vastaus = await self.hanki_ai_vastaus(prompt)
        embed = discord.Embed(title="🔮 Kristallipallo", description=vastaus or "Sumuista on...", color=0x9b59b6)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa (1-6)")
    async def roll_dice(self, interaction: discord.Interaction):
        tulos = random.randint(1, 6)
        await interaction.response.send_message(f"🎲 Noppa heitti: **{tulos}**")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
