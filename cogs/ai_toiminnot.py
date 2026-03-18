import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os
import json

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käytetään V1-rajapintaa (EI beta), joka on vakain
        self.url = "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent"

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä (Suora yhteys)")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return await interaction.followup.send("❌ API-avain puuttuu Railwaysta!")

        # Googlen vaatima JSON-rakenne
        payload = {
            "contents": [{
                "parts": [{"text": kysymys}]
            }]
        }

        try:
            async with aiohttp.ClientSession() as session:
                # Avain lisätään URL-parametriksi
                async with session.post(f"{self.url}?key={api_key}", json=payload) as resp:
                    data = await resp.json()
                    
                    if resp.status == 200:
                        # Haetaan vastaus tekstinä
                        vastaus = data['candidates'][0]['content']['parts'][0]['text']
                        
                        embed = discord.Embed(
                            title="🤖 TeräsBot AI",
                            description=vastaus[:1950],
                            color=0x3498db
                        )
                        embed.set_footer(text=f"Kysyjä: {interaction.user.name} | API: v1 Stable")
                        await interaction.followup.send(embed=embed)
                    else:
                        # Jos tulee virhe, saamme nyt TARKAN syyn Googlelta
                        msg = data.get('error', {}).get('message', 'Tuntematon virhe')
                        await interaction.followup.send(f"❌ Google API virhe ({resp.status}): {msg}")

        except Exception as e:
            await interaction.followup.send(f"❌ Yhteysvirhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
