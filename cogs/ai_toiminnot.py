import discord
from discord.ext import commands, tasks
import aiohttp
import os
from datetime import datetime

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    async def hanki_ai_teksti(self, prompt):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as resp:
                    data = await resp.json()
                    return data['candidates'][0]['content']['parts'][0]['text']
        except: return None

    @tasks.loop(hours=1)
    async def daily_loop(self):
        now = datetime.now()
        cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
        async for config in cursor:
            if now.hour == config.get("daily_q_time", 9):
                ch_id = config["daily_q_channel"]
                channel = self.bot.get_channel(ch_id) or await self.bot.fetch_channel(ch_id)
                if channel:
                    teksti = await self.hanki_ai_teksti("Keksi hauska päivän kysymys suomeksi.")
                    if teksti:
                        embed = discord.Embed(title="🤔 Päivän Kysymys!", description=teksti, color=0x3498db)
                        await channel.send(embed=embed)

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
