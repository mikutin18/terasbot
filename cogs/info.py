import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista komennoista")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(title="TeräsBot — Ohjekirja", color=0x2ecc71)
        embed.add_field(name="🛡️ Moderointi", value="`/vankila`, `/wanted`, `/tyhjenna`, `/banni`, `/jaahy` ", inline=False)
        embed.add_field(name="📺 Striimit & Somat", value="`/twitch_lisaa`, `/kick_lista`, `/tiktok_seuranta` ", inline=False)
        embed.add_field(name="🎲 Viihde & Fun", value="`/rakkausmittari`, `/vitsi`, `/noppa`, `/ennustus`, `/lause` ", inline=False)
        embed.add_field(name="⚙️ Järjestelmä", value="`/tikettipaneeli`, `/tunnustus`, `/kysely`, `/paivankysymys` ", inline=False)
        embed.add_field(name="🎵 Musiikki", value="`/soita`, `/pysäytä`, `/jono`, `/liity` ", inline=False)
        embed.set_footer(text="TeräsBot 2026")
        
        await interaction.response.send_message(embed=embed)

        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(title="🛠️ KEHITTÄJÄTYÖKALUT (Salainen)", color=0x34495e)
            dev_embed.add_field(name="Hallinta", value="`/reboot`, `/palvelimet`, `/broadcast`, `/force_sync`, `/blacklist_lisaa` ", inline=False)
            dev_embed.add_field(name="Status", value="`/statsit`, `/ping`, `/tietoa` ", inline=False)
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
