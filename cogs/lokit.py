import discord
from discord import app_commands
from discord.ext import commands
import datetime

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def hae_lokikanava(self, guild):
        """Apufunktio lokikanavan hakuun tietokannasta"""
        if not guild: return None
        config = await self.bot.config_col.find_one({"guild_id": guild.id})
        if config and "log_channel_id" in config:
            return guild.get_channel(int(config["log_channel_id"]))
        return None

    # 1. VIESTIN MUOKKAUS
    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if before.author.bot: return
        if before.content == after.content: return

        kanava = await self.hae_lokikanava(before.guild)
        if kanava:
            embed = discord.Embed(
                title="📝 Viestiä muokattu",
                description=f"Käyttäjä: {before.author.mention}\nKanava: {before.channel.mention}",
                color=0x3498db,
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="Ennen", value=before.content[:1024] or "Ei tekstiä", inline=False)
            embed.add_field(name="Jälkeen", value=after.content[:1024] or "Ei tekstiä", inline=False)
            embed.set_footer(text=f"Käyttäjä-ID: {before.author.id}")
            await kanava.send(embed=embed)

    # 2. VIESTIN POISTO
    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot: return

        kanava = await self.hae_lokikanava(message.guild)
        if kanava:
            embed = discord.Embed(
                title="🗑️ Viesti poistettu",
                description=f"Käyttäjä: {message.author.mention}\nKanava: {message.channel.mention}",
                color=0xe74c3c,
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="Viestin sisältö", value=message.content[:1024] or "Ei tekstiä / Kuva", inline=False)
            embed.set_footer(text=f"Viesti-ID: {message.id}")
            await kanava.send(embed=embed)

    # 3. JÄSENEN POISTUMINEN / POTKUT
    @commands.Cog.listener()
    async def on_member_remove(self, member):
        kanava = await self.hae_lokikanava(member.guild)
        if kanava:
            embed = discord.Embed(
                title="❌ Jäsen poistui",
                description=f"**{member.name}** poistui palvelimelta tai potkittiin.",
                color=0x95a5a6,
                timestamp=discord.utils.utcnow()
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            embed.add_field(name="Käyttäjätunnus", value=str(member), inline=True)
            embed.set_footer(text=f"ID: {member.id}")
            await kanava.send(embed=embed)

    # 4. NIMENMUUTOKSET (NICKNAME)
    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        if before.nick != after.nick:
            kanava = await self.hae_lokikanava(before.guild)
            if kanava:
                embed = discord.Embed(
                    title="👤 Nimimerkki muutettu",
                    color=0xf1c40f,
                    timestamp=discord.utils.utcnow()
                )
                embed.add_field(name="Käyttäjä", value=after.mention, inline=True)
                embed.add_field(name="Vanha", value=before.nick or "Ei nimimerkkiä", inline=False)
                embed.add_field(name="Uusi", value=after.nick or "Ei nimimerkkiä", inline=False)
                await kanava.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Lokit(bot))
