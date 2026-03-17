import discord
from discord import app_commands
from discord.ext import commands
import datetime

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tyhjenna", description="Poista tietty määrä viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Poistettu {len(deleted)} viestiä.", ephemeral=True)

    @app_commands.command(name="jaahy", description="Aseta käyttäjä jäähylle (Timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def jaahy(self, interaction: discord.Interaction, jasen: discord.Member, minuutit: int, syy: str = "Ei syytä"):
        duration = datetime.timedelta(minutes=minuutit)
        await jasen.timeout(duration, reason=syy)
        await interaction.response.send_message(f"🔇 {jasen.mention} on asetettu jäähylle {minuutit} minuutiksi. Syy: {syy}")

    @app_commands.command(name="porttikielto", description="Anna jäsenelle porttikielto palvelimelta")
    @app_commands.checks.has_permissions(ban_members=True)
    async def porttikielto(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä"):
        await jasen.ban(reason=syy)
        await interaction.response.send_message(f"🔨 {jasen.mention} on poistettu pysyvästi. Syy: {syy}")

    @app_commands.command(name="aseta_lokit", description="Valitse kanava, jonne botin lokit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_lokit(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"log_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lokit ohjattu kanavalle {kanava.mention}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
