import discord
from discord.ext import commands

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def hae_lokikanava(self, guild):
        # Haetaan asetettu lokikanava tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": guild.id})
        if config and "log_channel_id" in config:
            return guild.get_channel(int(config["log_channel_id"]))
        return None

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot: return
        
        kanava = await self.hae_lokikanava(message.guild)
        if kanava:
            embed = discord.Embed(
                title="🗑️ Viesti poistettu",
                description=f"**Käyttäjä:** {message.author.mention}\n**Kanava:** {message.channel.mention}",
                color=discord.Color.red()
            )
            embed.add_field(name="Sisältö:", value=message.content or "Ei tekstiä (mahdollisesti kuva)", inline=False)
            embed.set_footer(text=f"ID: {message.author.id}")
            await kanava.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if before.author.bot or before.content == after.content: return
        
        kanava = await self.hae_lokikanava(before.guild)
        if kanava:
            embed = discord.Embed(
                title="📝 Viestiä muokattu",
                description=f"**Käyttäjä:** {before.author.mention}\n**Kanava:** {before.channel.mention}",
                color=discord.Color.orange()
            )
            embed.add_field(name="Ennen:", value=before.content, inline=False)
            embed.add_field(name="Jälkeen:", value=after.content, inline=False)
            await kanava.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        if before.display_name != after.display_name:
            kanava = await self.hae_lokikanava(before.guild)
            if kanava:
                embed = discord.Embed(
                    title="👤 Nimimerkki vaihdettu",
                    description=f"**Käyttäjä:** {before.mention}",
                    color=discord.Color.blue()
                )
                embed.add_field(name="Vanha:", value=before.display_name, inline=True)
                embed.add_field(name="Uusi:", value=after.display_name, inline=True)
                await kanava.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Lokit(bot))
