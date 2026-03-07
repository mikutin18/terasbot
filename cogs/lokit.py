import discord
from discord import app_commands  # TÄMÄ PUUTTUI
from discord.ext import commands

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message_delete(self, m):
        if m.author.bot or not m.guild: return
        conf = await self.bot.config_col.find_one({"guild_id": m.guild.id})
        ch_id = conf.get("log_channel") if conf else None
        ch = self.bot.get_channel(int(ch_id)) if ch_id else None
        if ch: 
            embed = discord.Embed(title="🗑️ Viesti poistettu", color=0xe74c3c)
            embed.add_field(name="Lähettäjä", value=m.author.mention)
            embed.add_field(name="Sisältö", value=m.content or "Ei tekstiä")
            await ch.send(embed=embed)

    @app_commands.command(name="lokit_tila", description="📈 Tarkista lokijärjestelmän tila")
    async def log_status(self, interaction: discord.Interaction):
        await interaction.response.send_message("📈 Lokijärjestelmä: **Aktiivinen** ja valmiina valvomaan.")

async def setup(bot):
    await bot.add_cog(Lokit(bot))
