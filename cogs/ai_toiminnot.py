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
        # Oletusasetukset, Gemini 2.0 Flash
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava automaattisille päivän kysymyksille")
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Admin-oikeudet vaaditaan.", ephemeral=True)
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"daily_q_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    @tasks.loop(hours=1)
    async def daily_loop(self):
        now = datetime.now()
        cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
        async for config in cursor:
            target_hour = config.get("daily_q_time", 9)
            if now.hour == target_hour:
                ch_id = config["daily_q_channel"]
                channel = self.bot.get_channel(ch_id) or await self.bot.fetch_channel(ch_id)
                if channel:
                    try:
                        tyylit = ["hauska", "syvällinen", "outo"]
                        prompt = f"Keksi yksi {random.choice(tyylit)} kysymys suomeksi Discord-yhteisölle. Vain kysymys."
                        response = self.client.models.generate_content(
                            model="gemini-2.0-flash",
                            contents=prompt
                        )
                        embed = discord.Embed(title="🤔 Päivän Kysymys!", description=response.text, color=0x3498db)
                        await channel.send(embed=embed)
                    except Exception as e:
                        print(f"❌ AI-automaatiovirhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
