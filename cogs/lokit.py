import discord
from discord.ext import commands
from datetime import datetime

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_log_channel(self, guild):
        """Hakee lokikanavan tietokannasta."""
        if self.bot.db is not None:
            conf = await self.bot.config_col.find_one({"guild_id": guild.id})
            if conf and "log_channel_id" in conf:
                return guild.get_channel(int(conf["log_channel_id"]))
        return None

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if before.author.bot or before.content == after.content:
            return
        
        log_ch = await self.get_log_channel(before.guild)
        if not log_ch: return

        embed = discord.Embed(
            title="📝 Viestiä muokattu",
            description=f"**Käyttäjä:** {before.author.mention}\n**Kanava:** {before.channel.mention}",
            color=0x3498db,
            timestamp=datetime.utcnow()
        )
        # Jos viesti on liian pitkä (yli 1024 merkkiä), katkaistaan se
        old_text = (before.content[:1020] + '...') if len(before.content) > 1024 else before.content
        new_text = (after.content[:1020] + '...') if len(after.content) > 1024 else after.content
        
        embed.add_field(name="Ennen:", value=old_text or "*(Ei tekstiä)*", inline=False)
        embed.add_field(name="Jälkeen:", value=new_text or "*(Ei tekstiä)*", inline=False)
        embed.set_footer(text=f"Käyttäjä-ID: {before.author.id}")
        
        await log_ch.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot: return
        
        log_ch = await self.get_log_channel(message.guild)
        if not log_ch: return

        embed = discord.Embed(
            title="🗑️ Viesti poistettu",
            description=f"**Käyttäjä:** {message.author.mention}\n**Kanava:** {message.channel.mention}",
            color=0xe74c3c,
            timestamp=datetime.utcnow()
        )
        embed.add_field(name="Sisältö:", value=message.content or "*(Ei tekstiä, mahdollisesti kuva)*", inline=False)
        embed.set_footer(text=f"Viesti-ID: {message.id}")
        
        await log_ch.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_join(self, member):
        log_ch = await self.get_log_channel(member.guild)
        if not log_ch: return
        
        embed = discord.Embed(
            title="📥 Uusi jäsen liittyi",
            description=f"{member.mention} liittyi palvelimelle.",
            color=0x2ecc71,
            timestamp=datetime.utcnow()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Tunnus:", value=f"{member.name}#{member.discriminator}", inline=True)
        embed.add_field(name="Tilin ikä:", value=discord.utils.format_dt(member.created_at, style='R'), inline=True)
        
        await log_ch.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        log_ch = await self.get_log_channel(member.guild)
        if not log_ch: return
        
        embed = discord.Embed(
            title="📤 Jäsen poistui",
            description=f"**{member.name}** lähti palvelimelta.",
            color=0x95a5a6,
            timestamp=datetime.utcnow()
        )
        await log_ch.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Lokit(bot))
