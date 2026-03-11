import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio
import datetime

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tyhjenna", description="🧹 Poista viestejä")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"🧹 Poistettu {len(deleted)} viestiä.", ephemeral=True)

    @app_commands.command(name="jaahy", description="⏳ Jäähy (timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        await kayttaja.timeout(datetime.timedelta(minutes=minuutit))
        await interaction.response.send_message(f"⏳ {kayttaja.mention} laitettu {minuutit} min jäähylle.")

    @app_commands.command(name="estä_käyttäjä", description="🚫 Estä käyttäjä (Blacklist)")
    @app_commands.checks.has_permissions(administrator=True)
    async def blacklist_add(self, interaction: discord.Interaction, kayttaja: discord.User, syy: str = "Ei syytä"):
        if self.bot.db is None: return
        await self.bot.db.blacklist.update_one(
            {"_id": kayttaja.id},
            {"$set": {"syy": syy, "estaja": interaction.user.name}},
            upsert=True
        )
        await interaction.response.send_message(f"🚫 {kayttaja.name} estetty botista.")

    @app_commands.command(name="poista_esto", description="✅ Poista botti-esto")
    @app_commands.checks.has_permissions(administrator=True)
    async def blacklist_remove(self, interaction: discord.Interaction, kayttaja_id: str):
        if self.bot.db is None: return
        result = await self.bot.db.blacklist.delete_one({"_id": int(kayttaja_id)})
        if result.deleted_count > 0:
            await interaction.response.send_message(f"✅ Käyttäjän `{kayttaja_id}` esto poistettu.")
        else:
            await interaction.response.send_message("⚠️ ID:tä ei löytynyt.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
