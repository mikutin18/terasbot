import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os
import json

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Ensisijainen ja varajärjestelmä
        self.urls = [
            "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent",
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
        ]

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä (v1/v1beta auto-fix)")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return await interaction.followup.send("❌ API-avain puuttuu ympäristömuuttujista!")

        payload = {"contents": [{"parts": [{"text": kysymys}]}]}
        
        async with aiohttp.ClientSession() as session:
            for url in self.urls:
                try:
                    async with session.post(f"{url}?key={api_key}", json=payload, timeout=10) as resp:
                        data = await resp.json()
                        
                        if resp.status == 200:
                            vastaus = data['candidates'][0]['content']['parts'][0]['text']
                            await interaction.followup.send(vastaus[:2000])
                            return # Lopetetaan heti kun tärppää!
                        
                        elif resp.status == 404:
                            print(f"Yhteyspiste {url} antoi 404, kokeillaan seuraavaa...")
                            continue # Kokeillaan listan seuraavaa URLia
                            
                        else:
                            error_msg = data.get('error', {}).get('message', 'Tuntematon virhe')
                            await interaction.followup.send(f"❌ Google hylkäsi pyynnön ({resp.status}): {error_msg}")
                            return
                except Exception as e:
                    print(f"Virhe pyynnössä osoitteeseen {url}: {e}")
            
            # Jos kumpikaan URL ei toiminut
            await interaction.followup.send("❌ Kaikki yhteyspisteet antoivat 404. Google ei ole vielä aktivoinut tiliäsi. Odota 15-60min laskutuksen vahvistuksesta.")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
