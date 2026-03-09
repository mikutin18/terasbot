import discord
from discord import app_commands
from discord.ext import commands, tasks
from google import genai # Uusi kirjasto
import os
import random
from datetime import datetime

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Uusi tapa alustaa client
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    # ... (muut komennot pysyvät ennallaan) ...

    @tasks.loop(hours=1)
    async def daily_loop(self):
        # ... (alkuosa ennallaan) ...
        try:
            tyylit = ["hauska", "syvällinen", "nörtti", "outo"]
            prompt = f"Keksi yksi {random.choice(tyylit)} kysymys suomeksi Discord-yhteisölle. Vain kysymys."
            
            # Uusi syntaksi generointiin:
            response = self.client.models.generate_content(
                model="gemini-2.0-flash", 
                contents=prompt
            )
            
            embed = discord.Embed(title="🤔 Päivän Kysymys!", description=response.text, color=0x3498db)
            # ... (loppuosa ennallaan) ...
