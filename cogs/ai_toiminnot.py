import discord
from discord import app_commands
from discord.ext import commands, tasks
import google.generativeai as palautus_ai
import os
import random
from datetime import datetime

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        palautus_ai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        self.model = palautus_ai.GenerativeModel('gemini-1.5-flash')
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    @tasks.loop(hours=1)
    async def daily_loop(self):
        now = datetime.now()
        cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
        async for config in cursor:
            if now.hour == config.get("daily_q_time", 9):
                ch_id = config["daily_q_channel"]
                try:
                    channel = self.bot.get_channel(ch_id) or await self.bot.fetch_channel(ch_id)
                    if channel:
                        response = self.model.generate_content("Keksi yksi hauska suomenkielinen kysymys Discordiin.")
                        embed = discord.Embed(title="🤔 Päivän Kysymys!", description=response.text, color=0x3498db)
                        await channel.send(embed=embed)
                except Exception as e:
                    print(f"❌ AI-loop virhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
