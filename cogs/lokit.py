import discord
from discord.ext import commands
from datetime import datetime

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_log_channel(self, guild):
        """Hakee lokikanavan tietokannasta main.py:n kautta."""
        # Varmistetaan että config_col on olemassa
        if not hasattr(self.bot, 'config_col') or self.bot.config_col is None:
            return None
            
        conf = await self.bot.config_col.find_one({"guild_id": guild.id})
        if conf and "modlog_channel_id" in conf:
            return guild.get_channel(int(conf["modlog_channel_id"]))
        return None

    # --- VIESTILOKIT ---

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot or not message.guild: return
        
        channel = await self.get_log_channel(message.guild)
        if channel:
            embed = discord.Embed(
                title="🗑️ Viesti poistettu", 
                color=discord.Color.red(), 
                timestamp=datetime.utcnow()
            )
            embed.add_field(name="Lähettäjä", value=message.author.mention)
            embed.add_field(name="Kanava", value=message.channel.mention)
            
            # Tarkistetaan onko sisältöä (jos viesti on vanha, se ei välttämättä ole välimuistissa)
            content = message.content if message.content else "*Ei tekstiä tai viesti liian vanha välimuistiin.*"
            embed.add_field(name="Sisältö", value=content[:1024], inline=False)
            
            await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if before.author.bot or before.content == after.content or not before.guild: return
        
        channel = await self.get_log_channel(before.guild)
        if channel:
            embed = discord.Embed(
                title="📝 Viestiä muokattu", 
                color=discord.Color.orange(), 
                timestamp=datetime.utcnow()
            )
            embed.add_field(name="Muokkaaja", value=before.author.mention)
            embed.add_field(name="Kanava", value=before.channel.mention)
            embed.add_field(name="Ennen", value=before.content[:1024] or "*Tyhjä*", inline=False)
            embed.add_field(name="Jälkeen", value=after.content[:1024] or "*Tyhjä*", inline=False)
            
            await channel.send(embed=embed)

    # --- JÄSENLOKIT ---

    @commands.Cog.listener()
    async def on_member_join(self, member):
        channel = await self.get_log_channel(member.guild)
        if channel:
            embed = discord.Embed(
                title="📥 Jäsen liittyi", 
                description=f"{member.mention} liittyi palvelimelle.",
                color=discord.Color.green(), 
                timestamp=datetime.utcnow()
            )
            # Moderni tapa näyttää käyttäjänimi (ilman #0000 jos mahdollista)
            embed.add_field(name="Käyttäjätunnus", value=str(member))
            embed.add_field(name="Tunnus (ID)", value=member.id)
            embed.set_thumbnail(url=member.display_avatar.url)
            await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        channel = await self.get_log_channel(member.guild)
        if channel:
            embed = discord.Embed(
                title="📤 Jäsen poistui", 
                description=f"**{member}** poistui palvelimelta.",
                color=discord.Color.dark_grey(), 
                timestamp=datetime.utcnow()
            )
            embed.add_field(name="Tunnus (ID)", value=member.id)
            embed.set
