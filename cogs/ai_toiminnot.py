import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import aiohttp
import os

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    # --- AUTOMAATTISET PÄIVÄN KYSYMYKSET ---
    @tasks.loop(minutes=60)
    async def daily_loop(self):
        now = datetime.datetime.now()
        # Lähetetään kysymys joka aamu klo 09:00
        if now.hour == 9:
            async for config in self.bot.config_col.find({"daily_q_channel": {"$exists": True}}):
                channel_id = config.get("daily_q_channel")
                channel = self.bot.get_channel(int(channel_id))
                if channel:
                    prompt = "Keksi mielenkiintoinen, syvällinen tai hauska päivän kysymys suomeksi keskustelun herättämiseksi. Vain yksi kysymys."
                    vastaus = await self.bot.get_cog("Viihde").hanki_ai_vastaus(prompt)
                    
                    embed = discord.Embed(title="📅 Päivän Kysymys", description=vastaus, color=0x3498db)
                    embed.set_footer(text="Automaattinen päivän kysymys | 2026")
                    await channel.send(embed=embed)

    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava automaattisille kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id}, 
            {"$set": {"daily_q_channel": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset lähetetään jatkossa kanavalle: {kanava.mention}")

    @app_commands.command(name="paivankysymys", description="🤔 Pyydä AI:lta päivän polttava kysymys heti")
    async def manual_daily_q(self, interaction: discord.Interaction):
        await interaction.response.defer()
        prompt = "Keksi mielenkiintoinen, syvällinen tai hauska päivän kysymys suomeksi. Vain yksi kysymys."
        viihde_cog = self.bot.get_cog("Viihde")
        
        if viihde_cog:
            vastaus = await viihde_cog.hanki_ai_vastaus(prompt)
            embed = discord.Embed(title="📅 Päivän Kysymys", description=vastaus or "Mitä teit tänään?", color=0x3498db)
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("❌ Viihde-moduuli ei ole ladattu.")

    # --- AI ASETUKSET ---
    @app_commands.command(name="aseta_ai_kanava", description="💬 Kanava, jossa AI vastaa automaattisesti")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_ai_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"ai_channel": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ AI aktivoitu kanavalla: {kanava.mention}")

    @app_commands.command(name="ai_asetukset", description="⚙️ Muokkaa AI:n ohjeistusta (Vain kehittäjä/Admin)")
    async def ai_settings(self, interaction: discord.Interaction, ohjeistus: str):
        # Tarkistetaan onko käyttäjä owner tai admin
        if interaction.user.id == 1467498145041744165 or interaction.user.guild_permissions.administrator:
            await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"ai_instruction": ohjeistus}}, upsert=True)
            await interaction.response.send_message(f"✅ AI-ohjeistus päivitetty.")
        else:
            await interaction.response.send_message("❌ Vain ylläpito voi muuttaa tätä.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
