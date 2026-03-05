import discord
from discord.ext import commands
from datetime import datetime

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_log_channel(self, guild):
        """Hakee lokikanavan tietokannasta."""
        config = await self.bot.config_col.find_one({"guild_id": guild.id})
        if config and "log_channel_id" in config:
            return self.bot.get_channel(int(config["log_channel_id"]))
        return None

    # 📝 VIESTIN MUOKKAUS -LOKI
    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if before.author.bot: return
        channel = await self.get_log_channel(before.guild)
        if not channel: return

        embed = discord.Embed(
            title="📝 Viestiä muokattu",
            description=f"Käyttäjä: {before.author.mention}\nKanava: {before.channel.mention}",
            color=0xffa500,
            timestamp=datetime.utcnow()
        )
        embed.add_field(name="Vanha viesti", value=before.content or "(Ei tekstiä)", inline=False)
        embed.add_field(name="Uusi viesti", value=after.content or "(Ei tekstiä)", inline=False)
        embed.set_footer(text=f"Käyttäjä-ID: {before.author.id}")
        await channel.send(embed=embed)

    # 🗑️ VIESTIN POISTO -LOKI
    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot: return
        channel = await self.get_log_channel(message.guild)
        if not channel: return

        embed = discord.Embed(
            title="🗑️ Viesti poistettu",
            description=f"Käyttäjä: {message.author.mention}\nKanava: {message.channel.mention}",
            color=0xff0000,
            timestamp=datetime.utcnow()
        )
        embed.add_field(name="Sisältö", value=message.content or "(Ei tekstiä)", inline=False)
        embed.set_footer(text=f"Käyttäjä-ID: {message.author.id}")
        await channel.send(embed=embed)

    # 👋 TERVETULOVIESI
    @commands.Cog.listener()
    async def on_member_join(self, member):
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        # Käytetään joko määritettyä tervetulokanavaa tai yleistä lokikanavaa
        channel_id = config.get("welcome_channel_id") or config.get("log_channel_id")
        if not channel_id: return
        
        channel = self.bot.get_channel(int(channel_id))
        if not channel: return

        embed = discord.Embed(
            title="👋 Tervetuloa!",
            description=f"Tervetuloa palvelimelle {member.mention}! Olet meidän **{len(member.guild.members)}.** jäsen.",
            color=0x2ecc71,
            timestamp=datetime.utcnow()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_image(url="https://i.imgur.com/vHqY7G7.png") # Voit vaihtaa tämän oman palvelimesi banneriin
        await channel.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Lokit(bot))
