import discord
from discord import app_commands
from discord.ext import commands, tasks
from google import genai  # Uusi kirjasto
import os
import random
from datetime import datetime

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Uusi tapa alustaa Gemini 1.5 Flash
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    # --- 1. YLEINEN AI-CHAT ---
    @app_commands.command(name="aseta_ai_kanava", description="📍 Aseta kanava jatkuvalle AI-keskustelulle")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_ai_chat(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"ai_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ AI-keskustelukanava asetettu: {kanava.mention}")

    # --- 2. PÄIVÄN KYSYMYS ASETUKSET ---
    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava automaattisille päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"daily_q_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset ilmestyvät tänne: {kanava.mention}")

    @app_commands.command(name="aseta_paivankysymys_aika", description="⏰ Aseta lähetysaika (0-23)")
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
            await interaction.response.send_message("❌ Syötä tunti väliltä 0-23.")

    # --- 3. TESTIKOMENTO ---
    @app_commands.command(name="testi_kysymys", description="🕵️ Testaa päivän kysymyksen generointia")
    async def test_q(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        try:
            tyylit = ["hauska", "syvällinen", "nörtti", "outo"]
            valittu = random.choice(tyylit)
            prompt = f"Keksi yksi {valittu} kysymys suomeksi Discord-yhteisölle. Vain kysymys."
            
            # Uusi tapa generoida sisältöä
            response = self.client.models.generate_content(
                model="gemini-1.5-flash", 
                contents=prompt
            )
            
            embed = discord.Embed(title="🤔 Testikysymys", description=response.text, color=0x3498db)
            embed.set_footer(text=f"Tyyli: {valittu} • TeräsBot AI")
            await interaction.followup.send(embed=embed)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

    # --- AUTOMAATTINEN LOOPPI ---
    @tasks.loop(hours=1)
    async def daily_loop(self):
        now = datetime.now()
        cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
        async for config in cursor:
            target_hour = config.get("daily_q_time", 9)
            if now.hour == target_hour:
                channel = self.bot.get_channel(config["daily_q_channel"])
                if channel:
                    try:
                        tyylit = ["hauska", "syvällinen", "nörtti", "outo"]
                        prompt = f"Keksi yksi {random.choice(tyylit)} kysymys suomeksi Discord-yhteisölle. Vain kysymys."
                        
                        response = self.client.models.generate_content(
                            model="gemini-1.5-flash", 
                            contents=prompt
                        )
                        
                        embed = discord.Embed(title="🤔 Päivän Kysymys!", description=response.text, color=0x3498db)
                        embed.set_footer(text=f"Klo {target_hour}:00 • TeräsBot AI")
                        await channel.send(embed=embed)
                    except Exception as e:
                        print(f"Loop-virhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
