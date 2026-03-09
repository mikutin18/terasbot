import discord
from discord import app_commands
from discord.ext import commands, tasks
import google.generativeai as genai # Päivitetty kirjasto
import os
import random
from datetime import datetime

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Alustetaan Gemini-asiakas uuden kirjaston mukaisesti
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        # Käytetään gemini-1.5-flash -mallia (vakaa versio)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Käynnistetään automaattinen looppi
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    # --- 1. AI-KANAVAN ASETUS ---
    @app_commands.command(name="aseta_ai_kanava", description="📍 Aseta kanava jatkuvalle AI-keskustelulle")
    async def set_ai_chat(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Tämä vaatii järjestelmänvalvojan oikeudet.", ephemeral=True)

        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"ai_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ AI-keskustelukanava asetettu: {kanava.mention}")

    # --- 2. PÄIVÄN KYSYMYKSEN ASETUKSET ---
    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava automaattisille päivän kysymyksille")
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Tämä vaatii järjestelmänvalvojan oikeudet.", ephemeral=True)

        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"daily_q_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset ilmestyvät tänne: {kanava.mention}")

    @app_commands.command(name="aseta_paivankysymys_aika", description="⏰ Aseta klo-aika kysymykselle (0-23)")
    async def set_daily_time(self, interaction: discord.Interaction, tunti: int):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Tämä vaatii järjestelmänvalvojan oikeudet.", ephemeral=True)

        if 0 <= tunti <= 23:
            await self.bot.config_col.update_one(
                {"guild_id": interaction.guild_id},
                {"$set": {"daily_q_time": tunti}},
                upsert=True
            )
            await interaction.response.send_message(f"✅ Päivän kysymys lähetetään nyt klo {tunti}:00.")
        else:
            await interaction.response.send_message("❌ Anna tunti väliltä 0-23.")

    # --- 3. KAIKKI ASETUKSET -KOMENTO ---
    @app_commands.command(name="ai_asetukset", description="📋 Näytä nykyiset AI-kanava-asetukset")
    async def show_settings(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Vain adminit voivat nähdä asetukset.", ephemeral=True)

        config = await self.bot.config_col.find_one({"guild_id": interaction.guild_id})
        
        if not config:
            return await interaction.response.send_message("❌ Asetuksia ei ole vielä määritetty.")
        
        ai_ch = self.bot.get_channel(config.get("ai_channel"))
        q_ch = self.bot.get_channel(config.get("daily_q_channel"))
        q_time = config.get("daily_q_time", 9)

        embed = discord.Embed(title="⚙️ TeräsBot AI-asetukset", color=0x2ecc71)
        embed.add_field(name="Chat-kanava", value=ai_ch.mention if ai_ch else "Ei asetettu", inline=False)
        embed.add_field(name="Päivän kysymys -kanava", value=q_ch.mention if q_ch else "Ei asetettu", inline=False)
        embed.add_field(name="Lähetysaika", value=f"Klo {q_time}:00", inline=False)
        
        await interaction.response.send_message(embed=embed)

    # --- AUTOMAATIO-LOOPPI (Päivän Kysymys) ---
    @tasks.loop(hours=1)
    async def daily_loop(self):
        now = datetime.now()
        # Haetaan kaikki palvelimet, joilla on kanava asetettu
        cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
        async for config in cursor:
            target_hour = config.get("daily_q_time", 9)
            if now.hour == target_hour:
                channel = self.bot.get_channel(config["daily_q_channel"])
                if channel:
                    try:
                        tyylit = ["hauska", "syvällinen", "nörtti", "outo"]
                        prompt = f"Keksi yksi {random.choice(tyylit)} kysymys suomeksi Discord-yhteisölle. Vain kysymys."
                        
                        # Päivitetty generointikutsu uuden kirjaston mukaan
                        response = self.model.generate_content(prompt)
                        
                        embed = discord.Embed(title="🤔 Päivän Kysymys!", description=response.text, color=0x3498db)
                        embed.set_footer(text=f"Asetettu aika: {target_hour}:00")
                        await channel.send(embed=embed)
                    except Exception as e:
                        print(f"AI-automaatiovirhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
