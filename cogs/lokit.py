import discord
from discord.ext import commands

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if config and "welcome_channel_id" in config:
            channel = self.bot.get_channel(int(config["welcome_channel_id"]))
            if channel:
                embed = discord.Embed(
                    title="👋 Tervetuloa!", 
                    description=f"Tervetuloa palvelimelle, {member.mention}! Mukava saada sinut mukaan.", 
                    color=0x2ecc71
                )
                embed.set_thumbnail(url=member.display_avatar.url)
                await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot: return
        config = await self.bot.config_col.find_one({"guild_id": message.guild.id})
        if config and "log_channel_id" in config:
            channel = self.bot.get_channel(int(config["log_channel_id"]))
            if channel:
                embed = discord.Embed(title="🗑️ Viesti poistettu", color=0xe74c3c)
                embed.add_field(name="Lähettäjä", value=message.author.mention)
                embed.add_field(name="Kanava", value=message.channel.mention)
                embed.add_field(name="Sisältö", value=message.content or "Ei tekstiä", inline=False)
                await channel.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Lokit(bot))
