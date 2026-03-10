import discord
from discord import app_commands
from discord.ext import commands, tasks

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_loop.start()

    def cog_unload(self):
        self.check_loop.cancel()

    @tasks.loop(minutes=5)
    async def check_loop(self):
        pass

    @app_commands.command(name="striimi_kanava", description="📍 Aseta ilmoituskanava")
    async def set_notify_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"striimi_ilmoitus_kanava": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    twitch_group = app_commands.Group(name="twitch", description="Twitch-seuranta")

    @twitch_group.command(name="lisaa", description="Lisää seurattava striimaaja")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["twitch_follows"].update_one({"guild_id": interaction.guild_id, "twitch_name": nimi.lower()}, {"$set": {"twitch_name": nimi.lower()}}, upsert=True)
        await interaction.response.send_message(f"✅ Lisätty seurantaan: {nimi}")

    @twitch_group.command(name="testi", description="🧪 Testaa striimi-ilmoitusta")
    async def twitch_test(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.send_message(f"🧪 Testataan ilmoitusta nimellä: {nimi}")

async def setup(bot):
    await bot.add_cog(Striimit(bot))
