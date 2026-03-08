import discord
from discord import app_commands
from discord.ext import commands, tasks
import google.generativeai as genai
import os
import random
from datetime import datetime

class Paivankysymys(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava automaattisille päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"daily_q_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset ilmestyvät tänne: {kanava.mention}")

    @app_commands.command(name="aseta_paivankysymys_aika", description="⏰ Aseta moneltako kysymys lähetetään (0-23)")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_time(self, interaction: discord.Interaction, tunti: int):
        if 0 <= tunti <= 23:
            await self.bot.config_col.update_one(
                {"guild_id": interaction.guild_id},
                {"$set": {"daily_q_time": tunti}},
                upsert=True
            )
            await interaction.response.send_message(f"✅ Päivän kysymys lähetetään nyt klo {tunti}:00.")
        else:
            await interaction.response.send_message("❌ Anna tunti väliltä 0-23.")

    @tasks.loop(hours=1)
    async def daily_loop(self):
        now = datetime.now()
        cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
        async for config in cursor:
            # Haetaan asetettu aika tai käytetään oletusta 9
            target_hour = config.get("daily_q_time", 9)
            
            if now.hour == target_hour:
                channel = self.bot.get_channel(config["daily_q_channel"])
                if channel:
                    try:
                        tyylit = ["hauska", "syvällinen", "nörtti", "outo"]
                        prompt = f"Keksi yksi {random.choice(tyylit)} kysymys Discord-yhteisölle suomeksi. Vain kysymys."
                        response = self.model.generate_content(prompt)
                        
                        embed = discord.Embed(title="🤔 Päivän Kysymys!", description=response.text, color=0x3498db)
                        embed.set_footer(text=f"TeräsBot AI • Klo {target_hour}:00")
                        await channel.send(embed=embed)
                    except Exception as e:
                        print(f"Virhe: {e}")

async def setup(bot):
    await bot.add_cog(Paivankysymys(bot))
