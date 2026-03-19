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
        self.db = bot.db["ai_muisti"]

    # --- 1. KOMENTO MUISTIN TYHJENTÄMISEEN ---
    @app_commands.command(name="unohda", description="Clear your conversation memory with TERÄSBOT")
    async def unohda(self, interaction: discord.Interaction):
        user_id = str(interaction.user.id)
        result = await self.db.delete_many({"user_id": user_id})
        
        if result.deleted_count > 0:
            await interaction.response.send_message("Selvä homma! Pyyhin muistini, aloitetaan puhtaalta pöydältä. 🧼🤖", ephemeral=True)
        else:
            await interaction.response.send_message("Eipä mulla ollutkaan mitään tallennettuna susta! 😊", ephemeral=True)

    # --- 2. PERUS KYSY-KOMENTO (MUISTILLA) ---
    @app_commands.command(name="kysy", description="Chat with TERÄSBOT (with memory)")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        user_id = str(interaction.user.id)
        api_key = os.getenv("GROQ_API_KEY")

        # Haetaan muisti (5 viestiä)
        muisti_cursor = self.db.find({"user_id": user_id}).sort("timestamp", -1).limit(5)
        vanhat_viestit = []
        async for doc in muisti_cursor:
            vanhat_viestit.append({"role": "assistant", "content": doc["vastaus"]})
            vanhat_viestit.append({"role": "user", "content": doc["kysymys"]})
        vanhat_viestit.reverse()

        system_instruction = (
            "Olet TERÄSBOT, rento suomalainen Discord-käyttäjä. "
            "Muistat aiemman keskustelun ja vastaat sen perusteella luonnollisesti. "
            "Ole ytimekäs, käytä hymiöitä ja vältä robottimaista puhetta."
        )

        messages = [{"role": "system", "content": system_instruction}]
        messages.extend(vanhat_viestit)
        messages.append({"role": "user", "content": kysymys})

        try:
            vastaus = await self.get_groq_response(messages, api_key)
            if vastaus:
                await self.db.insert_one({
                    "user_id": user_id,
                    "kysymys": kysymys,
                    "vastaus": vastaus,
                    "timestamp": datetime.utcnow()
                })
                await interaction.followup.send(vastaus[:2000])
        except Exception as e:
            await interaction.followup.send(f"❌ Jotain meni vikaan: {e}")

    # --- 3. ÄLYKÄS SÄÄ-NEUVOJA (APUFUNKTIO) ---
    # Tätä funktiota voit kutsua sää-cogistasi tai käyttää suoraan tässä
    async def get_groq_response(self, messages, api_key):
        headers = {
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": messages,
            "temperature": 0.7
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(self.url, json=payload, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data['choices'][0]['message']['content']
                return None

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
