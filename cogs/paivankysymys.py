import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
import aiohttp
import random

class PaivanKysymys(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lahetetty_tanaan = False
        self.url = "https://api.api.groq.com/openai/v1/chat/completions" # Groq API URL
        self.kysymys_loop.start()

    def cog_unload(self):
        self.kysymys_loop.cancel()

    async def hae_ai_kysymys(self):
        """Pyytää Groqilta päivän kysymyksen."""
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return "Mikä on tavoitteesi tälle päivälle? ✨"

        system_instruction = (
            "Olet yhteisön keskustelun herättäjä. Keksi yksi mielenkiintoinen, hauska tai "
            "pohdintaa herättävä 'Päivän kysymys' suomeksi. Aihe vapaa (pelit, elämä, teknologia). "
            "Pidä lyhyenä ja käytä emojeita. Vastaa PELKKÄ kysymys."
        )

        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "system", "content": system_instruction}],
            "temperature": 0.8
        }
        headers = {
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json"
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content'].strip()
        except Exception as e:
            print(f"⚠️ AI-virhe kysymyksen haussa: {e}")
        
        # Varakysymykset jos AI epäonnistuu
        varalla = [
            "Mikä on paras peli jota olet pelannut tänä vuonna? 🎮",
            "Jos voisit matkustaa mihin tahansa juuri nyt, minne menisit? ✈️",
            "Mikä on paras tapa aloittaa aamu? ☕",
            "Mikä teknologia on muuttanut elämääsi eniten? 📱"
        ]
        return random.choice(varalla)

    @tasks.loop(minutes=30)
    async def kysymys_loop(self):
        """Tarkistaa kellonajan ja lähettää kysymyksen klo 10:00."""
        await self.bot.wait_until_ready()
        
        nyt = datetime.datetime.now()
        
        # Tarkistetaan onko kello 10 ja ettei ole vielä lähetetty
        if nyt.hour == 10 and not self.lahetetty_tanaan:
            # Käydään läpi kaikki palvelimet joissa botti on
            async for config in self.bot.config_col.find({"kysymys_kanava": {"$exists": True}}):
                guild_id = int(config["guild_id"])
                channel_id = int(config["kysymys_kanava"])
                
                guild = self.bot.get_guild(guild_id)
                if guild:
                    kanava = guild.get_channel(channel_id)
                    if kanava:
                        kysymys = await self.hae_ai_kysymys()
                        
                        embed = discord.Embed(
                            title="📅 Päivän Kysymys",
                            description=f"### {kysymys}",
                            color=0x9b59b6,
                            timestamp=datetime.datetime.now()
