import discord
from discord.ext import commands

class Lokit(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @commands.Cog.listener()
    async def on_message_delete(self, m):
        conf = await self.bot.config_col.find_one({"guild_id": m.guild.id})
        ch_id = conf.get("log_channel") if conf else None
        ch = self.bot.get_channel(int(ch_id)) if ch_id else None
        if ch: await ch.send(f"🗑️ Viesti poistettu: {m.content}")

    @app_commands.command(name="lokit_tila")
    async def log_status(self, interaction: discord.Interaction): await interaction.response.send_message("📈 Lokit: Aktiivinen")

async def setup(bot): await bot.add_cog(Lokit(bot))
