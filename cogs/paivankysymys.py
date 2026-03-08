import discord
from discord import app_commands
from discord.ext import commands, tasks
import google.generativeai as genai
import os
from datetime import datetime

class Paivankysymys(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Konfiguroidaan Gemini
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Käynnistetään silmukka
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    @app_commands.command(name="aseta_kysymyskanava", description="📍 Aseta kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_q_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"question_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset ilmestyvät nyt tänne klo 09:00: {kanava.mention}")

    @app_commands.command(name="testaa_kysymys", description="🕵️ Lähetä päivän kysymys välittömästi (vain testausta varten)")
    async def test_q(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        try:
            prompt = "Keksi yksi mielenkiintoinen, lyhyt ja hauska kysymys Discord-yhteisölle. Vain kysymys, ei muuta tekstiä."
            response = self.model.generate_content(prompt)
            
            embed = discord.Embed(
                title="🤔 Päivän Kysymys (Testi)",
                description=response.text,
                color=0x3498db
            )
            embed.set_footer(text="TeräsBot AI • Testitila")
            await interaction.followup.send(embed=embed)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

    @tasks.loop(hours=1)
    async def daily_loop(self):
        now = datetime.now()
        # MUUTETTU: Lähetetään kysymys joka päivä klo 09:00
        if now.hour != 9:
            return

        cursor = self.bot.config_col.find({"question_channel": {"$exists": True}})
        async for config in cursor:
            guild = self.bot.get_guild(config["guild_id"])
            if not guild: continue
            
            channel = self.bot.get_channel(config["question_channel"])
            if channel:
                try:
                    prompt = "Keksi yksi mielenkiintoinen, lyhyt ja hauska kysymys Discord-yhteisölle. Vain kysymys, ei muuta tekstiä."
                    response = self.model.generate_content(prompt)
                    
                    embed = discord.Embed(
                        title="🤔 Päivän Kysymys!",
                        description=response.text,
                        color=0x3498db
                    )
                    embed.set_footer(text="TeräsBot AI • Vastaa ja aloita keskustelu!")
                    await channel.send(embed=embed)
                except Exception as e:
                    print(f"Virhe automaattisessa lähetyksessä: {e}")

async def setup(bot):
    await bot.add_cog(Paivankysymys(bot))