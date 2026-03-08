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
        # Määritetään Gemini 3 Flash
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava automaattisille päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        # Käytetään uniikkia avainta "daily_q_channel"
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"daily_q_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset ilmestyvät tänne klo 09:00: {kanava.mention}")

    @app_commands.command(name="testaa_kysymys", description="🕵️ Lähetä päivän kysymys välittömästi testinä")
    async def test_q(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        try:
            tyylit = [
                "hauska ja mahdoton 'Kumman valitsisit' -kysymys",
                "syvällinen ja filosofinen pohtiva kysymys",
                "pelaamiseen tai teknologiaan liittyvä kiistanalainen kysymys",
                "outo ja yllättävä arkipäivän faktaan perustuva kysymys"
            ]
            valittu = random.choice(tyylit)
            prompt = f"Keksi yksi {valittu} suomeksi Discord-yhteisölle. Vain kysymys, ei muuta tekstiä."
            response = self.model.generate_content(prompt)
            
            embed = discord.Embed(title="🤔 Päivän Kysymys (Testi)", description=response.text, color=0x3498db)
            embed.set_footer(text=f"Tyyli: {valittu} • TeräsBot AI")
            await interaction.followup.send(embed=embed)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

    @tasks.loop(hours=1)
    async def daily_loop(self):
        now = datetime.now()
        # Lähetys klo 09:00 aamulla
        if now.hour != 9:
            return

        cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
        async for config in cursor:
            channel = self.bot.get_channel(config["daily_q_channel"])
            if channel:
                try:
                    tyylit = [
                        "hauska ja mahdoton 'Kumman valitsisit' -kysymys",
                        "syvällinen ja filosofinen pohtiva kysymys",
                        "pelaamiseen tai teknologiaan liittyvä kiistanalainen kysymys",
                        "outo ja yllättävä arkipäivän faktaan perustuva kysymys"
                    ]
                    valittu = random.choice(tyylit)
                    prompt = f"Keksi yksi {valittu} suomeksi Discord-yhteisölle. Vain kysymys, ei muuta tekstiä."
                    response = self.model.generate_content(prompt)
                    
                    embed = discord.Embed(title="🤔 Päivän Kysymys!", description=response.text, color=0x3498db)
                    embed.set_footer(text=f"Tyyli: {valittu} • TeräsBot AI • Klo 09:00")
                    await channel.send(embed=embed)
                except Exception as e:
                    print(f"Virhe automaattisessa lähetyksessä: {e}")

async def setup(bot):
    await bot.add_cog(Paivankysymys(bot))
