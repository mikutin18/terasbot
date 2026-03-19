import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os
import random

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.url = "https://api.groq.com/openai/v1/chat/completions"

    @app_commands.command(name="kysy", description="🤖 Kysy TERÄSBOTilta (Ihmisläheinen versio)")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        if not kysymys or kysymys.strip() == "":
            await interaction.response.send_message("Heitäpä joku kysymys!", ephemeral=True)
            return

        await interaction.response.defer()
        
        api_key = os.getenv("GROQ_API_KEY")
        
        # TÄMÄ ON SE TAIKA: Uusi, ihmismäisempi ohjeistus
        system_instruction = (
            "Olet TERÄSBOT, rento ja reilu suomalainen Discord-käyttäjä. "
            "Älä puhu kuin robotti tai virallinen assistentti. "
            "Käytä luonnollista kieltä, välillä hymiöitä (kuten 😊, 👍, 🤖) ja vastaa lyhyesti mutta ytimekkäästi. "
            "Vältä pitkiä listoja ja luetteloita, ellei käyttäjä erikseen kysy ohjeita. "
            "Voit olla välillä hieman humoristinen, mutta pysy aina avuliaana."
        )

        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": str(kysymys)}
            ],
            "temperature": 0.9, # Nostettu arvoa -> enemmän luovuutta ja vaihtelua
            "top_p": 0.9 # Auttaa pitämään vastaukset järkevinä mutta vapaampina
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
                        await interaction.followup.send("Nyt tuli pieni tekninen häiriö, kokeilepa kohta uusiksi! 🤖")
                        
        except Exception as e:
            await interaction.followup.send(f"❌ Koodivirhe: {str(e)}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
