import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import random
import asyncio

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.automaatio_looppi.start()

    def cog_unload(self):
        self.automaatio_looppi.cancel()

    @tasks.loop(minutes=60)
    async def automaatio_looppi(self):
        await self.bot.wait_until_ready()
        nyt = datetime.datetime.now()
        
        for guild in self.bot.guilds:
            config = await self.bot.config_col.find_one({"guild_id": guild.id})
            if not config: continue

            # Käytetään nimenomaan kysymyskanavaa
            q_channel_id = config.get("question_channel_id")
            if q_channel_id:
                channel = self.bot.get_channel(int(q_channel_id))
                if channel and nyt.hour == 12:
                    kysymykset = ["Kuuluuko ananas pizzaan?", "PC vai Konsoli?", "Kissa vai koira?"]
                    valittu = random.choice(kysymykset)
                    embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{valittu}**", color=0x2d55ff)
                    await channel.send(embed=embed)

    @app_commands.command(name="kysy_nyt", description="❓ Lähetä päivän kysymys heti (Ilman reaktioita)")
    @app_commands.checks.has_permissions(administrator=True)
    async def kysy_nyt(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{kysymys}**", color=0x2d55ff)
        await interaction.channel.send(embed=embed)
        await interaction.response.send_message("✅ Lähetetty puhtaana!", ephemeral=True)

    @app_commands.command(name="kysely", description="📊 Luo kysely (Sisältää reaktiot)")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="📊 Kysely", description=kysymys, color=0x2d55ff)
        await interaction.response.send_message("✅ Kysely luotu!", ephemeral=True)
        v = await interaction.channel.send(embed=embed)
        await v.add_reaction("✅")
        await v.add_reaction("❌")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
