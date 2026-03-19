import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käytetään kaikkein tavallisinta v1-osoitetta
        self.url = "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent"

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        api_key = os.getenv("GEMINI_API_KEY")
        # Varmistetaan, ettei avaimessa ole vahingossa välilyöntejä
        api_key = api_key.strip() if api_key else None
        
        payload = {
            "contents": [{"parts": [{"text": kysymys}]}]
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.url}?key={api_key}", json=payload) as resp:
                    data = await resp.json()
                    
                    if resp.status == 200:
                        vastaus = data['candidates'][0]['content']['parts'][0]['text']
                        await interaction.followup.send(vastaus[:2000])
                    else:
                        # Jos tämä epäonnistuu, vika on 100% Googlen tilin rajoituksessa
                        error_msg = data.get('error', {}).get('message', 'Tuntematon virhe')
                        await interaction.followup.send(f"❌ Google hylkäsi pyynnön: {error_msg}")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe koodissa: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
