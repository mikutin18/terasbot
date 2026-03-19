import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Groqin API-osoite
        self.url = "https://api.groq.com/openai/v1/chat/completions"

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä (Groq Llama 3)")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        api_key = os.getenv("GROQ_API_KEY")
        
        # Viestin runko Groqin ymmärtämässä muodossa
        payload = {
            "model": "llama3-8b-8192",
            "messages": [
                {"role": "system", "content": "Olet avulias suomenkielinen assistentti."},
                {"role": "user", "content": kysymys}
            ],
            "temperature": 0.7
        }
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self.url, json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        vastaus = data['choices'][0]['message']['content']
                        await interaction.followup.send(vastaus[:2000])
                    else:
                        error_text = await resp.text()
                        await interaction.followup.send(f"❌ Groq-virhe: {resp.status}")
                        print(f"DEBUG: {error_text}")
        except Exception as e:
            await interaction.followup.send(f"❌ Koodivirhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
