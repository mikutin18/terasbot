import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Kokeillaan näitä molempia automaattisesti
        self.urls = [
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent",
            "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent"
        ]

    @app_commands.command(name="kysy", description="🤖 Kysy Geminiltä (Auto-fix versio)")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        api_key = os.getenv("GEMINI_API_KEY")
        
        async with aiohttp.ClientSession() as session:
            for url in self.urls:
                payload = {"contents": [{"parts": [{"text": kysymys}]}]}
                try:
                    async with session.post(f"{url}?key={api_key}", json=payload) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            vastaus = data['candidates'][0]['content']['parts'][0]['text']
                            await interaction.followup.send(vastaus[:2000])
                            return # Onnistui! Lopetetaan tähän.
                        else:
                            print(f"URL {url} epäonnistui statuskoodilla {resp.status}")
                except Exception as e:
                    print(f"Virhe kokeillessa {url}: {e}")

            # Jos kumpikaan ei toiminut:
            await interaction.followup.send("❌ Google antaa edelleen 404-virhettä. Järjestelmä ei ole vielä aktivoitunut laskutuksen vahvistuksesta huolimatta. Kokeile 15min päästä uudelleen.")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
