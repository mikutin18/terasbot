import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import random

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.automaatio_looppi.start()

    @tasks.loop(minutes=60)
    async def automaatio_looppi(self):
        await self.bot.wait_until_ready()
        nyt = datetime.datetime.now()
        for guild in self.bot.guilds:
            config = await self.bot.config_col.find_one({"guild_id": guild.id})
            if config and "question_channel_id" in config:
                channel = self.bot.get_channel(int(config["question_channel_id"]))
                if channel and nyt.hour == 12:
                    kysymykset = ["Kuuluuko ananas pizzaan?", "PC vai Konsoli?", "Kissa vai koira?"]
                    valittu = random.choice(kysymykset)
                    embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{valittu}**", color=0x2d55ff)
                    await channel.send(embed=embed) # Lähetetään ilman reaktioita

    @app_commands.command(name="kysely", description="📊 Luo kysely (Sisältää reaktiot)")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="📊 Kysely", description=kysymys, color=0x2d55ff)
        await interaction.response.send_message("✅ Kysely luotu!", ephemeral=True)
        v = await interaction.channel.send(embed=embed)
        await v.add_reaction("✅")
        await v.add_reaction("❌")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
