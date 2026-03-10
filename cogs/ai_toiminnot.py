import discord
from discord import app_commands
from discord.ext import commands, tasks

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    @tasks.loop(hours=24)
    async def daily_loop(self):
        pass

    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava päivän kysymyksille")
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"daily_q_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Päivän kysymykset kanavalle: {kanava.mention}")

    @app_commands.command(name="aseta_ai_kanava", description="💬 Kanava, jossa AI vastaa automaattisesti")
    async def set_ai_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"ai_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ AI aktivoitu kanavalla: {kanava.mention}")

    @app_commands.command(name="ai_asetukset", description="⚙️ Muokkaa AI:n ohjeistusta")
    async def ai_settings(self, interaction: discord.Interaction, ohjeistus: str):
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"ai_instruction": ohjeistus}}, upsert=True)
        await interaction.response.send_message(f"✅ AI-ohjeistus päivitetty.")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
