import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Vaihdetaan osoite käyttämään 'gemini-1.5-flash-latest'
        self.url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash-latest:generateContent"

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        api_key = os.getenv("GEMINI_API_KEY")
        payload = {"contents": [{"parts": [{"text": kysymys}]}]}

        try:
            async with aiohttp.ClientSession() as session:
                # Kokeillaan v1beta-versiota, joka on ilmaisille/uusille tileille avoimempi
                async with session.post(f"{self.url}?key={api_key}", json=payload) as resp:
                    data = await resp.json()
                    
                    if resp.status == 200:
                        vastaus = data['candidates'][0]['content']['parts'][0]['text']
                        await interaction.followup.send(vastaus[:2000])
                    else:
                        msg = data.get('error', {}).get('message', 'Tuntematon virhe')
                        # Jos vieläkin 404, kokeillaan vanhaa gemini-pro -mallia varalta
                        if resp.status == 404:
                            alt_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={api_key}"
                            async with session.post(alt_url, json=payload) as alt_resp:
                                if alt_resp.status == 200:
                                    alt_data = await alt_resp.json()
                                    vastaus = alt_data['candidates'][0]['content']['parts'][0]['text']
                                    return await interaction.followup.send(f"🤖 (Varamalli): {vastaus[:1900]}")
                        
                        await interaction.followup.send(f"❌ API sanoi: {msg} (Koodi: {resp.status})")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
