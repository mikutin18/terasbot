import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.url = "https://api.groq.com/openai/v1/chat/completions"

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä (Groq Llama 3.3)")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        if not kysymys or kysymys.strip() == "":
            await interaction.response.send_message("Kirjoita jotain kysyttävää!", ephemeral=True)
            return

        await interaction.response.defer()
        
        api_key = os.getenv("GROQ_API_KEY")
        
        # Päivitetty malli: llama-3.3-70b-versatile (erittäin tehokas ja uusi)
        payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {
                    "role": "user", 
                    "content": str(kysymys)
                }
            ],
            "temperature": 0.7
        }
        
        headers = {
            "Authorization": f"Bearer {api_key.strip()}",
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
                        error_msg = data.get('error', {}).get('message', 'Malli- tai yhteysvirhe')
                        await interaction.followup.send(f"❌ Groq-virhe: {error_msg}")
                        
        except Exception as e:
            await interaction.followup.send(f"❌ Koodivirhe: {str(e)}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))import discord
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
        # Tarkistetaan ettei kysymys ole tyhjä
        if not kysymys or kysymys.strip() == "":
            await interaction.response.send_message("Kirjoita jotain kysyttävää!", ephemeral=True)
            return

        await interaction.response.defer()
        
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            await interaction.followup.send("❌ API-avain (GROQ_API_KEY) puuttuu Railwayssa!")
            return

        # Varmistetaan viestirunko (Standardi OpenAI-muoto)
        payload = {
            "model": "llama3-8b-8192",
            "messages": [
                {
                    "role": "user", 
                    "content": str(kysymys)
                }
            ],
            "temperature": 0.7,
            "max_tokens": 1024
        }
        
        headers = {
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json"
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self.url, json=payload, headers=headers) as resp:
                    data = await resp.json()
                    
                    if resp.status == 200:
                        vastaus = data['choices'][0]['message']['content']
                        # Discord viestin maksimipituus on 2000 merkkiä
                        if len(vastaus) > 2000:
                            await interaction.followup.send(vastaus[:1990] + "...")
                        else:
                            await interaction.followup.send(vastaus)
                    else:
                        # Tulostetaan tarkempi virheviesti botin lokeihin
                        error_msg = data.get('error', {}).get('message', 'Tuntematon virhe')
                        print(f"DEBUG GROQ ERROR: {data}")
                        await interaction.followup.send(f"❌ Groq hylkäsi pyynnön: {error_msg}")
                        
        except Exception as e:
            await interaction.followup.send(f"❌ Koodivirhe: {str(e)}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
