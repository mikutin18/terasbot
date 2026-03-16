import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
import json
import asyncio
from google import genai

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = getattr(bot, 'ai', None)
        self.muisti_raja = 10

        if not self.client:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                try:
                    # Alustetaan uusi google-genai Client (v1)
                    self.client = genai.Client(
                        api_key=api_key,
                        http_options={'api_version': 'v1'}
                    )
                    print("✅ AI-toiminnot: Client alustettu (v1).")
                except Exception as e:
                    print(f"❌ AI-Client virhe: {e}")

        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    async def hae_muisti(self, user_id):
        if not hasattr(self.bot, 'db'): return []
        data = await self.bot.db.ai_muisti.find_one({"user_id": user_id})
        return data.get("historia", []) if data else []

    async def tallenna_muisti(self, user_id, viesti, vastaus):
        if not hasattr(self.bot, 'db'): return
        hist = await self.hae_muisti(user_id)
        hist.append({"role": "user", "parts": [{"text": viesti}]})
        hist.append({"role": "model", "parts": [{"text": vastaus}]})
        if len(hist) > self.muisti_raja * 2: hist = hist[-20:]
        await self.bot.db.ai_muisti.update_one({"user_id": user_id}, {"$set": {"historia": hist}}, upsert=True)

    async def generoi_kysymys(self):
        if not self.client: 
            return None
        
        prompt = "Luo suomenkielinen päivän peliaiheinen kysymys. Vastaa VAIN JSON-muodossa: {\"question\": \"teksti\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
        
        try:
            # Käytetään asyncio.to_thread, jotta bot ei jäädy odottaessa
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model="gemini-1.5-flash",
                contents=prompt
            )
            
            if not response or not response.text:
                return None
                
            text = response.text.strip()
            
            # Poistetaan mahdolliset markdown-koodiblokit (```json ... ```)
            if text.startswith("```"):
                text = text.strip("`").replace("json", "", 1).strip()
            
            return json.loads(text)
            
        except Exception as e:
            print(f"❌ Virhe kysymyksen generoinnissa: {e}")
            return None

    @tasks.loop(hours=24)
    async def daily_loop(self):
        """Tämä suoritetaan kerran päivässä."""
        # Tähän voi lisätä kanavan ID:n, jonne haluat kysymyksen
        # kanava = self.bot.get_channel(KANAVA_ID_TÄHÄN)
        # if kanava:
        #     data = await self.generoi_kysymys()
        #     # Lähetyslogiikka...
        pass

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
