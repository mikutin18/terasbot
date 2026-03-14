import discord
from discord.ext import commands

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def hae_kanava(self, guild):
        if self.bot.config_col is None: return None
        config = await self.bot.config_col.find_one({"guild_id": guild.id})
        if config and "log_channel_id" in config:
            return guild.get_channel(int(config["log_channel_id"]))
        return None

    @commands.Cog.listener()
    async def on_message_delete(self, msg):
        if msg.author.bot: return
        chan = await self.hae_kanava(msg.guild)
        if chan:
            emb = discord.Embed(title="🗑️ Viesti poistettu", color=0xe74c3c)
            emb.add_field(name="Käyttäjä", value=msg.author.mention)
            emb.add_field(name="Sisältö", value=msg.content or "Ei tekstiä")
            await chan.send(embed=emb)

async def setup(bot):
    await bot.add_cog(Lokit(bot))
