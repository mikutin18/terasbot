import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import json

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.api_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä (Suora yhteys)")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        if not self.bot.ai_key:
            return await interaction.followup.send("❌ API-avain puuttuu!")

        # Valmistellaan data Googlen vaatimaan muotoon
        payload = {
            "contents": [{
                "parts": [{"text": kysymys}]
            }]
        }
        
        params = {"key": self.bot.ai_key}

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self.api_url, params=params, json=payload) as resp:
                    data = await resp.json()
                    
                    if resp.status == 200:
                        # Poimitaan vastaus JSON-rakenteesta
                        vastaus = data['candidates'][0]['content']['parts'][0]['text']
                        
                        embed = discord.Embed(
                            title="🤖 TeräsBot AI",
                            description=vastaus[:1900],
                            color=0x3498db
                        )
                        await interaction.followup.send(embed=embed)
                    else:
                        # Jos API antaa virheen, näemme nyt sen oikean syyn
                        virhe_viesti = data.get('error', {}).get('message', 'Tuntematon virhe')
                        await interaction.followup.send(f"❌ API Virhe ({resp.status}): {virhe_viesti}")

        except Exception as e:
            await interaction.followup.send(f"❌ Yhteysvirhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
