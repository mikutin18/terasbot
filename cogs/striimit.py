import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_streams = {}
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.check_loop.start()

    def cog_unload(self):
        self.check_loop.cancel()

    # Twitch-logiikka (get_twitch_token ja announce_live kuten aiemmin)
    # Varmista että announce_live käyttää myös suoraa aiohttp-kutsua!

    @app_commands.command(name="striimi_kanava", description="📍 Aseta ilmoituskanava")
    async def set_notify_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"striimi_ilmoitus_kanava": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    twitch_group = app_commands.Group(name="twitch", description="Twitch-seuranta")

    @twitch_group.command(name="lisaa", description="Lisää Twitch-seuraaja")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["twitch_follows"].update_one({"guild_id": interaction.guild_id, "twitch_name": nimi.lower()}, {"$set": {"twitch_name": nimi.lower()}}, upsert=True)
        await interaction.response.send_message(f"✅ Lisätty seurantaan: {nimi}")

async def setup(bot):
    await bot.add_cog(Striimit(bot))
