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
        if nyt.hour == 12:
            async for guild_config in self.bot.config_col.find({"question_channel_id": {"$exists": True}}):
                channel = self.bot.get_channel(int(guild_config["question_channel_id"]))
                if channel:
                    kysymykset = ["Kuuluuko ananas pizzaan?", "PC vai Konsoli?", "Kissa vai koira?"]
                    embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{random.choice(kysymykset)}**", color=0x2d55ff)
                    await channel.send(embed=embed)

    @app_commands.command(name="kysely", description="📊 Luo kysely reaktioilla")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="📊 Kysely", description=kysymys, color=0x2d55ff)
        await interaction.response.send_message("✅ Kysely luotu!", ephemeral=True)
        v = await interaction.channel.send(embed=embed)
        await v.add_reaction("✅")
        await v.add_reaction("❌")

    @app_commands.command(name="tunnustus", description="🕵️ Lähetä anonyymi viesti")
    async def confession(self, interaction: discord.Interaction, viesti: str):
        # Etsitään lokikanava tunnustusta varten
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        channel_id = config.get("log_channel_id")
        if channel_id:
            channel = self.bot.get_channel(int(channel_id))
            embed = discord.Embed(title="🕵️ Anonyymi Tunnustus", description=viesti, color=0x2b2d31)
            await channel.send(embed=embed)
            await interaction.response.send_message("✅ Tunnustus lähetetty!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Lokikanavaa ei ole asetettu.", ephemeral=True)

    @app_commands.command(name="tikettipaneeli", description="🎫 Luo uusi asiakaspalvelutiketti")
    async def ticket_panel(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🎫 Asiakaspalvelu", 
            description="Tarvitsetko apua? Avaa uusi tiketti ylläpidolle.", 
            color=0x2d55ff
        )
        await interaction.response.send_message("✅ Tikettipaneeli luotu!", embed=embed)

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
