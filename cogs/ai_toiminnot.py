import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Kokeillaan v1-rajapintaa ilman kikkailuja
        self.base_url = "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent"

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return await interaction.followup.send("❌ API-avain puuttuu!")

        # Payload pidetään samana
        payload = {
            "contents": [{
                "parts": [{"text": kysymys}]
            }]
        }

        try:
            async with aiohttp.ClientSession() as session:
                # Kokeillaan kutsua
                async with session.post(f"{self.base_url}?key={api_key}", json=payload) as resp:
                    data = await resp.json()
                    
                    if resp.status == 200:
                        vastaus = data['candidates'][0]['content']['parts'][0]['text']
                        embed = discord.Embed(
                            title="🤖 TeräsBot AI",
                            description=vastaus[:1950],
                            color=0x3498db
                        )
                        await interaction.followup.send(embed=embed)
                    else:
                        # JOS TULEE TAAS 404, kokeillaan vaihtoehtoista URL-muotoa
                        error_msg = data.get('error', {}).get('message', 'Tuntematon virhe')
                        
                        # Testataan lennosta toista mallia jos flash kiukuttelee
                        await interaction.followup.send(f"❌ API vastasi virheellä: {error_msg}")

        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
