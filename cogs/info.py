import discord
from discord import app_commands
from discord.ext import commands
import time

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()

    @app_commands.command(name="bot_info", description="🤖 Tietoa botin tilasta ja tekniikasta")
    async def b_info(self, interaction: discord.Interaction):
        # Lasketaan päälläoloaika
        uptime = time.strftime("%Hh %Mm %Ss", time.gmtime(time.time() - self.start_time))
        
        embed = discord.Embed(
            title="🤖 TeräsBot v3.0", 
            description="Moderni ja älykäs monitoimibotti.", 
            color=0x2d55ff
        )
        embed.add_field(name="Tekniikka", value="Python & Discord.py\nMongoDB\nGemini 3 Flash AI", inline=True)
        embed.add_field(name="Tilastot", value=f"Palvelimia: {len(self.bot.guilds)}\nUptime: {uptime}", inline=True)
        embed.set_footer(text="Kehittäjä: Miku Sojakka | 2026")
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="ohje", description="📜 Listaus kaikista komennoista")
    async def help_cmd(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📜 TeräsBot Ohjekirja", 
            description="Tässä on kooste tärkeimmistä komennoista ryhmittäin:", 
            color=0x2ecc71
        )
        
        embed.add_field(name="🧠 Tekoäly & Viihde", value="`/vitsi`, `/sää`, `/noppa`, `/testi_kysymys`", inline=False)
        embed.add_field(name="🎵 Musiikki", value="`/soita`, `/pysäytä`, `/liity`", inline=False)
        embed.add_field(name="📺 Striimit", value="`/twitch lisaa`, `/kick lisaa`, `/striimi_kanava`", inline=False)
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna`, `/banni`, `/jaahy`, `/aseta_lokikanava`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`/ai_asetukset`, `/aseta_ai_kanava`", inline=False)
        
        embed.set_footer(text="Vinkki: Kirjoita / ja komennon nimi nähdäksesi tarkemmat ohjeet.")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="ping", description="🏓 Tarkista botin viive")
    async def ping(self, interaction: discord.Interaction):
        latenssi = round(self.bot.latency * 1000)
        await interaction.response.send_message(f"🏓 Pong! Viive: **{latenssi}ms**")

async def setup(bot):
    await bot.add_cog(Info(bot))
