import discord
from discord.ext import commands

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def hae_kanava(self, guild):
        """Hakee lokikanavan asetuksista."""
        if not hasattr(self.bot, 'config_col') or self.bot.config_col is None:
            return None
        config = await self.bot.config_col.find_one({"guild_id": guild.id})
        if config and "log_channel_id" in config:
            return guild.get_channel(int(config["log_channel_id"]))
        return None

    @commands.Cog.listener()
    async def on_message_delete(self, msg):
        """Kirjaa poistetut viestit."""
        if msg.author.bot or not msg.guild: return
        chan = await self.hae_kanava(msg.guild)
        if chan:
            emb = discord.Embed(title="🗑️ Viesti poistettu", color=0xe74c3c, timestamp=discord.utils.utcnow())
            emb.add_field(name="Käyttäjä", value=f"{msg.author.mention} ({msg.author.name})")
            emb.add_field(name="Kanava", value=msg.channel.mention)
            emb.add_field(name="Sisältö", value=msg.content[:1024] or "*Ei tekstiä (mahdollisesti kuva tai upotus)*", inline=False)
            await chan.send(embed=emb)

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        """Kirjaa muokatut viestit."""
        if before.author.bot or before.content == after.content: return
        chan = await self.hae_kanava(before.guild)
        if chan:
            emb = discord.Embed(title="📝 Viestiä muokattu", color=0x3498db, timestamp=discord.utils.utcnow())
            emb.add_field(name="Käyttäjä", value=before.author.mention)
            emb.add_field(name="Ennen", value=before.content[:1024] or "*Tyhjä*", inline=False)
            emb.add_field(name="Jälkeen", value=after.content[:1024] or "*Tyhjä*", inline=False)
            await chan.send(embed=emb)

    # --- CUSTOM LOKITUS AI-TOIMINNOILLE ---
    
    async def log_ai_usage(self, interaction, kysymys):
        """Metodi, jota ai_toiminnot.py voi kutsua."""
        chan = await self.hae_kanava(interaction.guild)
        if chan:
            emb = discord.Embed(title="🤖 AI-Kysely", color=0x9b59b6, timestamp=discord.utils.utcnow())
            emb.add_field(name="Käyttäjä", value=interaction.user.mention)
            emb.add_field(name="Kysymys", value=kysymys[:1024])
            await chan.send(embed=emb)

async def setup(bot):
    await bot.add_cog(Lokit(bot))
