import discord
from discord import app_commands
from discord.ext import commands
import datetime

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def hae_lokikanava(self, guild):
        """Hakee palvelinkohtaisen lokikanavan tietokannasta"""
        if not guild: return None
        config = await self.bot.config_col.find_one({"guild_id": guild.id})
        if config and "log_channel_id" in config:
            return guild.get_channel(int(config["log_channel_id"]))
        return None

    # --- PORTTIKIELLOT (BANS & UNBANS) ---

    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        kanava = await self.hae_lokikanava(guild)
        if kanava:
            embed = discord.Embed(
                title="🔨 Porttikielto annettu",
                description=f"Käyttäjä **{user.name}** on bännätty palvelimelta.",
                color=0xFF0000,
                timestamp=discord.utils.utcnow()
            )
            embed.set_thumbnail(url=user.display_avatar.url)
            embed.add_field(name="Käyttäjä", value=f"{user.mention} ({user.id})")
            await kanava.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_unban(self, guild, user):
        kanava = await self.hae_lokikanava(guild)
        if kanava:
            embed = discord.Embed(
                title="🔓 Porttikielto poistettu",
                description=f"Käyttäjän **{user.name}** porttikielto on kumottu.",
                color=0x2ECC71,
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="Käyttäjä", value=f"{user.name} ({user.id})")
            await kanava.send(embed=embed)

    # --- ROOLIT JA NIMIMERKIT ---

    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        kanava = await self.hae_lokikanava(before.guild)
        if not kanava: return

        # Roolimuutokset
        if before.roles != after.roles:
            added = [r.mention for r in after.roles if r not in before.roles]
            removed = [r.mention for r in before.roles if r not in after.roles]
            if added or removed:
                embed = discord.Embed(title="🛡️ Roolimuutokset", color=0x9B59B6, timestamp=discord.utils.utcnow())
                embed.set_author(name=after.display_name, icon_url=after.display_avatar.url)
                if added: embed.add_field(name="Annettu ✅", value=", ".join(added), inline=False)
                if removed: embed.add_field(name="Poistettu ❌", value=", ".join(removed), inline=False)
                await kanava.send(embed=embed)

        # Nimimerkin muutos
        if before.nick != after.nick:
            embed = discord.Embed(title="👤 Nimimerkki muutettu", color=0xF1C40F, timestamp=discord.utils.utcnow())
            embed.add_field(name="Käyttäjä", value=after.mention)
            embed.add_field(name="Vanha", value=before.nick or "Ei nimimerkkiä")
            embed.add_field(name="Uusi", value=after.nick or "Ei nimimerkkiä")
            await kanava.send(embed=embed)

    # --- VIESTILOKIT ---

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if before.author.bot or before.content == after.content: return
        kanava = await self.hae_lokikanava(before.guild)
        if kanava:
            embed = discord.Embed(title="📝 Viestiä muokattu", color=0x3498DB, timestamp=discord.utils.utcnow())
            embed.description = f"Käyttäjä: {before.author.mention}\nKanava: {before.channel.mention}"
            embed.add_field(name="Ennen", value=before.content[:1024] or "Tyhjä", inline=False)
            embed.add_field(name="Jälkeen", value=after.content[:1024] or "Tyhjä", inline=False)
            await kanava.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot: return
        kanava = await self.hae_lokikanava(message.guild)
        if kanava:
            embed = discord.Embed(title="🗑️ Viesti poistettu", color=0xE74C3C, timestamp=discord.utils.utcnow())
            embed.description = f"Käyttäjä: {message.author.mention}\nKanava: {message.channel.mention}"
            embed.add_field(name="Sisältö", value=message.content[:1024] or "Tyhjä/Kuva", inline=False)
            await kanava.send(embed=embed)

    # --- PUHEKANAVAT ---

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        kanava = await self.hae_lokikanava(member.guild)
        if not kanava: return

        if before.channel is None and after.channel is not None:
            await kanava.send(f"🎤 {member.mention} liittyi kanavalle `{after.channel.name}`")
        elif before.channel is not None and after.channel is None:
            await kanava.send(f"🔇 {member.mention} poistui kanavalta `{before.channel.name}`")
        elif before.channel != after.channel:
            await kanava.send(f"🔄 {member.mention} vaihtoi: `{before.channel.name}` ➡️ `{after.channel.name}`")

async def setup(bot):
    await bot.add_cog(Lokit(bot))
