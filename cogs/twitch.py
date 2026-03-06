import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
from datetime import datetime

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.session = aiohttp.ClientSession()

    async def hae_seurattavat(self, guild_id):
        doc = await self.bot.config_col.find_one({"guild_id": guild_id})
        return doc.get("twitch_channels", []) if doc else []

    @app_commands.command(name="massatwitch", description="💜 Lisää koko roolin jäsenet seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_twitch(self, interaction: discord.Interaction, rooli: discord.Role):
        # Lisätään roolin nimi tai jäsenet seurantalistaan
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"twitch_channels": rooli.name.lower()}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Rooli **{rooli.name}** on lisätty seurantaan!")

    @app_commands.command(name="twitch_lisaa", description="💜 Lisää yksittäinen kanava seurantaan")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"twitch_channels": nimi.lower()}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ **{nimi}** lisätty seurantaan!")

    @app_commands.command(name="twitch_lista", description="📜 Näytä seurattavat kanavat")
    async def twitch_list(self, interaction: discord.Interaction):
        seurattavat = await self.hae_seurattavat(interaction.guild.id)
        if not seurattavat:
            return await interaction.response.send_message("Lista on tyhjä.")
        await interaction.response.send_message(f"Seurattavat Twitch-kanavat: {', '.join(seurattavat)}")

    @app_commands.command(name="twitch_tyhjenna", description="🗑️ Poista kaikki seurannat")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_clear(self, interaction: discord.Interaction):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_channels": []}}
        )
        await interaction.response.send_message("🗑️ Twitch-lista tyhjennetty.")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
