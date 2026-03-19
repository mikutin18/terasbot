import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.url = "https://api.groq.com/openai/v1/chat/completions"

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä (Llama 3.1)")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        if not kysymys or kysymys.strip() == "":
            await interaction.response.send_message("Kirjoita jotain kysyttävää!", ephemeral=True)
            return

        await interaction.response.defer()
        
        # Haetaan avain ja poistetaan mahdolliset välilyönnit
        raw_key = os.getenv("GROQ_API_KEY")
        api_key = raw_key.strip() if raw_key else None
        
        if not api_key:
            await interaction.followup.send("❌ GROQ_API_KEY puuttuu Railwayn asetuksista!")
            return

        # Käytetään llama-3.1-8b-instant -mallia, joka on Groqin uusi suositus
        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [
                {
                    "role": "user", 
                    "content": str(kysymys)
                }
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
                    data = await resp.json()
                    
                    if resp.status == 200:
                        vastaus = data['choices'][0]['message']['content']
                        await interaction.followup.send(vastaus[:2000])
                    else:
                        error_msg = data.get('error', {}).get('message', 'Tuntematon virhe')
                        await interaction.followup.send(f"❌ Groq-virhe: {error_msg}")
                        
        except Exception as e:
            await interaction.followup.send(f"❌ Koodivirhe: {str(e)}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
