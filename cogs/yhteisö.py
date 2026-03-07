import discord
from discord import app_commands
from discord.ext import commands

class Yhteisö(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        conf = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        ch_id = conf.get("welcome_channel") if conf else None
        ch = self.bot.get_channel(int(ch_id)) if ch_id else None
        if ch:
            e = discord.Embed(title="👋 Tervetuloa!", description=f"Moi {member.mention}!", color=0x2ecc71)
            await ch.send(embed=e)

    @app_commands.command(name="tunnustus")
    async def confess(self, interaction: discord.Interaction, v: str):
        await interaction.response.send_message("🕵️ Lähetetty.", ephemeral=True)
        await interaction.channel.send(embed=discord.Embed(title="🕵️ Tunnustus", description=v))

    @app_commands.command(name="kysely")
    async def poll(self, interaction: discord.Interaction, k: str):
        await interaction.response.send_message(embed=discord.Embed(title="📊 Kysely", description=k))
        m = await interaction.original_response()
        await m.add_reaction("✅")
        await m.add_reaction("❌")

async def setup(bot): await bot.add_cog(Yhteisö(bot))
