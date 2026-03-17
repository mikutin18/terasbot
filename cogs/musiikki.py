import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp
import asyncio

# Asetukset yt-dlp:lle
YDL_OPTIONS = {
    'format': 'bestaudio/best',
    'noplaylist': True,
    'quiet': True,
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'mp3',
        'preferredquality': '192',
    }],
}

FFMPEG_OPTIONS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn',
}

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.queue = {} # Palvelinkohtaiset jonot

    async def join_vc(self, interaction: discord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message("❌ Sinun täytyy olla äänikanavalla!", ephemeral=True)
        
        channel = interaction.user.voice.channel
        if interaction.guild.voice_client:
            await interaction.guild.voice_client.move_to(channel)
        else:
            await channel.connect()
        return interaction.guild.voice_client

    @app_commands.command(name="soita", description="Soita musiikkia YouTubesta")
    async def soita(self, interaction: discord.Interaction, hakusana: str):
        await interaction.response.defer()
        vc = await self.join_vc(interaction)
        if not vc: return

        with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
            try:
                info = ydl.extract_info(f"ytsearch:{hakusana}", download=False)['entries'][0]
                url = info['url']
                title = info['title']
            except Exception as e:
                return await interaction.followup.send(f"❌ Virhe haussa: {e}")

        if vc.is_playing():
            if interaction.guild.id not in self.queue:
                self.queue[interaction.guild.id] = []
            self.queue[interaction.guild.id].append((url, title))
            await interaction.followup.send(f"➕ Lisätty jonoon: **{title}**")
        else:
            vc.play(discord.FFmpegPCMAudio(url, **FFMPEG_OPTIONS))
            await interaction.followup.send(f"🎶 Soitetaan nyt: **{title}**")

    @app_commands.command(name="pysayta", description="Pysäytä musiikki")
    async def pysayta(self, interaction: discord.Interaction):
        if interaction.guild.voice_client:
            interaction.guild.voice_client.stop()
            await interaction.response.send_message("⏹️ Musiikki pysäytetty.")
        else:
            await interaction.response.send_message("❌ Botti ei ole äänikanavalla.", ephemeral=True)

    @app_commands.command(name="poistu", description="Botti poistuu äänikanavalta")
    async def poistu(self, interaction: discord.Interaction):
        if interaction.guild.voice_client:
            await interaction.guild.voice_client.disconnect()
            await interaction.response.send_message("👋 Heippa!")
        else:
            await interaction.response.send_message("❌ En ole millään kanavalla.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
