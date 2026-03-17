import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.ffmpeg_opts = {'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5', 'options': '-vn'}

    @app_commands.command(name="soita", description="🎵 Soita musiikkia YouTubesta")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.defer()
        if not interaction.user.voice:
            return await interaction.followup.send("❌ Liity puhekanavalle!")

        vc = interaction.guild.voice_client or await interaction.user.voice.channel.connect()

        with yt_dlp.YoutubeDL({'format': 'bestaudio', 'quiet': True}) as ydl:
            info = ydl.extract_info(f"ytsearch:{haku}", download=False)['entries'][0]
            url = info['url']
        
        vc.play(discord.FFmpegOpusAudio(url, **self.ffmpeg_opts))
        await interaction.followup.send(f"🎶 Soitetaan: **{info['title']}**")

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
