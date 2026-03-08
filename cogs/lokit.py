import discord
from discord import app_commands
from discord.ext import commands

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- APUFUNKTIO LOKIKANAVAN HAKUUN ---
    async def get_log_channel(self, guild):
        conf = await self.bot.config_col.find_one({"guild_id": guild.id})
        ch_id = conf.get("log_channel") if conf else None
        if not ch_id: return None
        return self.bot.get_channel(int(ch_id))

    # --- KUUNTELIJAT ---

    @commands.Cog.listener()
    async def on_message_delete(self, m):
        if m.author.bot or not m.guild: return
        ch = await self.get_log_channel(m.guild)
        if ch:
            embed = discord.Embed(title="🗑️ Viesti poistettu", color=0xe74c3c, timestamp=m.created_at)
            embed.add_field(name="Lähettäjä", value=m.author.mention, inline=True)
            embed.add_field(name="Kanava", value=m.channel.mention, inline=True)
            embed.add_field(name="Sisältö", value=m.content or "*Ei tekstiä (ehkä kuva)*", inline=False)
            await ch.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_edit(self, ennen, jälkeen):
        if ennen.author.bot or ennen.content == jälkeen.content: return
        ch = await self.get_log_channel(ennen.guild)
        if ch:
            embed = discord.Embed(title="📝 Viestiä muokattu", color=0xf1c40f)
            # KORJATTU: value(...) -> value=...
            embed.add_field(name="Lähettäjä", value=ennen.author.mention, inline=True)
            embed.add_field(name="Kanava", value=ennen.channel.mention, inline=True)
            embed.add_field(name="Ennen", value=ennen.content[:1024] or "Tyhjä", inline=False)
            embed.add_field(name="Jälkeen", value=jälkeen.content[:1024] or "Tyhjä", inline=False)
            await ch.send(embed=embed)

    # --- KOMENNOT ---

    @app_commands.command(name="aseta_lokikanava", description="📍 Aseta kanava palvelimen lokeille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_log_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"log_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lokit ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="lokit_tila", description="📈 Tarkista lokijärjestelmän tila")
    async def log_status(self, interaction: discord.Interaction):
        ch = await self.get_log_channel(interaction.guild)
        status = f"✅ Aktiivinen (Kanava: {ch.mention})" if ch else "⚠️ Aktiivinen (Mutta kanavaa ei ole asetettu /aseta_lokikanava)"
        await interaction.response.send_message(f"📈 Lokijärjestelmä: {status}")

async def setup(bot):
    await bot.add_cog(Lokit(bot))
