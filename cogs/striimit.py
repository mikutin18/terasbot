import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_streams = {}
        # Varmistetaan, että looppi aloitetaan vain jos se on olemassa
        self.check_loop.start()

    def cog_unload(self):
        self.check_loop.cancel()

    @tasks.loop(minutes=1)
    async def check_loop(self):
        # Tyhjä runko, jotta moduuli ei kaadu. Voit lisätä Twitch-logiikan tähän.
        pass

    @app_commands.command(name="striimi_kanava", description="📍 Aseta kanava striimi-ilmoituksille")
    async def set_notify_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"striimi_ilmoitus_kanava": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Ilmoitukset kanavalle: {kanava.mention}")

    twitch_group = app_commands.Group(name="twitch", description="Twitch-seuranta")

    @twitch_group.command(name="lisaa", description="Lisää Twitch-seuranta")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["twitch_follows"].update_one({"guild_id": interaction.guild_id, "twitch_name": nimi.lower()}, {"$set": {"twitch_name": nimi.lower()}}, upsert=True)
        await interaction.response.send_message(f"✅ Lisätty: {nimi}")

    @twitch_group.command(name="testi", description="🧪 Testaa ilmoitusta")
    async def twitch_test(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.send_message(f"🧪 Testataan striimi-ilmoitusta nimellä: {nimi}")

async def setup(bot):
    await bot.add_cog(Striimit(bot))
