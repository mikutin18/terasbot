import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        api_key = os.getenv("GEMINI_API_KEY")
        
        # Testataan nämä kolme eri variaatiota
        malleja = [
            "gemini-1.5-flash",
            "gemini-1.5-pro",
            "gemini-pro"
        ]

        async with aiohttp.ClientSession() as session:
            for malli in malleja:
                # Huom: URL:ssä on nyt /v1/models/{malli}
                api_url = f"https://generativelanguage.googleapis.com/v1/models/{malli}:generateContent?key={api_key}"
                
                payload = {
                    "contents": [{"parts": [{"text": kysymys}]}]
                }

                try:
                    async with session.post(api_url, json=payload) as resp:
                        data = await resp.json()
                        
                        if resp.status == 200:
                            vastaus = data['candidates'][0]['content']['parts'][0]['text']
                            embed = discord.Embed(
                                title=f"🤖 TeräsBot ({malli})",
                                description=vastaus[:1950],
                                color=0x3498db
                            )
                            return await interaction.followup.send(embed=embed)
                        else:
                            print(f"Testi epäonnistui mallilla {malli}: {resp.status}")
                except Exception as e:
                    print(f"Virhe kokeilussa {malli}: {e}")

        await interaction.followup.send("❌ Yksikään malli (Flash, Pro, Gemini-Pro) ei vastannut. Tämä viittaa siihen, että API-avaimesi on rajoitettu tai Google-projektissasi on vikaa.")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
