import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os
from datetime import datetime

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.url = "https://api.groq.com/openai/v1/chat/completions"
        # Viitataan botin main-tiedostossa luotuun tietokantaan
        self.db = bot.db["ai_muisti"] 

    @app_commands.command(name="kysy", description="🤖 Keskustele TERÄSBOTin kanssa (muistilla)")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        user_id = str(interaction.user.id)
        api_key = os.getenv("GROQ_API_KEY")

        # 1. HAETAAN MUISTI TIETOKANNASTA (5 viimeisintä viestiä)
        muisti_cursor = self.db.find({"user_id": user_id}).sort("timestamp", -1).limit(5)
        vanhat_viestit = []
        async for doc in muisti_cursor:
            vanhat_viestit.append({"role": "assistant", "content": doc["vastaus"]})
            vanhat_viestit.append({"role": "user", "content": doc["kysymys"]})
        
        # Käännetään lista, jotta se on aikajärjestyksessä
        vanhat_viestit.reverse()

        # 2. RAKENNETAAN VIESTIPAKETTI
        system_instruction = (
            "Olet TERÄSBOT, rento suomalainen Discord-käyttäjä. "
            "Muistat aiemman keskustelun ja vastaat sen perusteella luonnollisesti. "
            "Ole ytimekäs, käytä hymiöitä ja vältä robottimaista puhetta."
        )

        messages = [{"role": "system", "content": system_instruction}]
        messages.extend(vanhat_viestit) # Lisätään historia
        messages.append({"role": "user", "content": kysymys}) # Lisätään uusi kysymys

        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": messages,
            "temperature": 0.8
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
                        
                        # 3. TALLENNETAAN UUSI KESKUSTELU MUISTIIN
                        await self.db.insert_one({
                            "user_id": user_id,
                            "kysymys": kysymys,
                            "vastaus": vastaus,
                            "timestamp": datetime.utcnow()
                        })
                        
                        await interaction.followup.send(vastaus[:2000])
                    else:
                        await interaction.followup.send("Muisti pätkii nyt hieman, yritäpä hetken päästä uudelleen! 🤖")
                        
        except Exception as e:
            await interaction.followup.send(f"❌ Koodivirhe muistinhallinnassa: {str(e)}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
