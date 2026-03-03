import discord
from discord.ext import commands
from datetime import datetime

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_log_channel(self, guild):
        conf = await self.bot.config_col.find_one({"guild_id": guild.id})
        if conf and "modlog_channel_id" in conf:
            return guild.get_channel(int(conf["modlog_channel_id"]))
        return None

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot: return
        
        channel = await self.get_log_channel(message.guild)
        if channel:
            embed = discord.Embed(title="🗑️ Viesti poistettu", color=discord.Color.red(), timestamp=datetime.utcnow())
            embed.add_field(name="Lähettäjä", value=message.author.mention)
            embed.add_field(name="Kanava", value=message.channel.mention)
            embed.add_field(name="Sisältö", value=message.content or "Ei tekstiä (mahdollisesti kuva)", inline=False)
            await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if before.author.bot or before.content == after.content: return
        
        channel = await self.get_log_channel(before.guild)
        if channel:
            embed = discord.Embed(title="📝 Viestiä muokattu", color=discord.Color.orange(), timestamp=datetime.utcnow())
            embed.add_field(name="Muokkaaja", value=before.author.mention)
            embed.add_field(name="Kanava", value=before.channel.mention)
            embed.add_field(name="Ennen", value=before.content, inline=False)
            embed.add_field(name="Jälkeen", value=after.content, inline=False)
            await channel.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Lokit(bot))