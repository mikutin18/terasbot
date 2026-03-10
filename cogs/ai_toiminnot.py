import discord
from discord import app_commands
from discord.ext import commands, tasks
from google import genai
import os
import random
from datetime import datetime

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    @tasks.loop(hours=1)
    async def daily_loop(self):
        now = datetime.now()
        cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
        async for config in cursor:
            target_hour = config.get("daily_q_time", 9)
            if now.hour == target_hour:
                ch_id = config["daily_q_channel"]
                try:
                    channel = self.bot.get_channel(ch_id) or await self.bot.fetch_channel(ch_id)
                    if channel:
                        prompt = "Keksi yksi hauska kysymys suomeksi Discord-yhteisölle. Vain kysymys."
                        
                        try:
                            # Kokeillaan experimental-nimeä
                            response = self.client.models.generate_content(model="gemini-2.0-flash-exp", contents=prompt)
                            teksti = response.text
                        except:
                            # Fallback 1.5 malliin
                            response = self.client.models.generate_content(model="gemini-1.5-flash", contents=prompt)
                            teksti = response.text
                            
                        embed = discord.Embed(title="🤔 Päivän Kysymys!", description=teksti, color=0x3498db)
                        await channel.send(embed=embed)
                except Exception as e:
                    print(f"❌ AI-automaatiovirhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
