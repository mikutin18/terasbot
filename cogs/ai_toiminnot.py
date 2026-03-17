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
        self.muisti_raja = 10
        
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            # Käytetään uutta google.genai Clientia
            self.client = genai.Client(api_key=api_key)
            print("✅ AI-toiminnot: Uusi google.genai alustettu.")
        else:
            self.client = None
            print("❌ AI-toiminnot: API-avain puuttuu!")

        if not self.daily_loop.is_running():
            self.daily_loop.start()

    async def hae_muisti(self, user_id):
        if not hasattr(self.bot, 'db'): return []
        data = await self.bot.db.ai_muisti.find_one({"user_id": user_id})
        return data.get("historia", []) if data else []

    @app_commands.command(name="kysy", description="Keskustele tekoälyn kanssa")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        if not self.client: return await interaction.followup.send("❌ AI ei käytössä.")

        try:
            # Uusi syntaksi: models.generate_content
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model="gemini-1.5-flash",
                contents=kysymys
            )
            vastaus = response.text
            
            if len(vastaus) > 2000:
                await interaction.followup.send(vastaus[:2000])
            else:
                await interaction.followup.send(vastaus)
        except Exception as e:
            print(f"❌ AI-virhe: {e}")
            await interaction.followup.send("🤖 Yhteys pätkii...")

    @tasks.loop(minutes=1)
    async def daily_loop(self):
        # (Sama logiikka kuin aiemmin...)
        pass

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
