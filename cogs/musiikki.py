import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.FFMPEG_OPTIONS = {'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5', 'options': '-vn'}
        self.YDL_OPTIONS = {'format': 'bestaudio', 'noplaylist': 'True'}

    @app_commands.command(name="liity", description="🔊 Botti liittyy puhekanavallesi")
    async def join(self, interaction: discord.Interaction):
        if interaction.user.voice:
            channel = interaction.user.voice.channel
            if interaction.guild.voice_client:
                await interaction.guild.voice_client.move_to(channel)
            else:
                await channel.connect()
            await interaction.response.send_message(f"✅ Liitytty kanavalle **{channel.name}**")
        else:
            await interaction.response.send_message("❌ Sinun täytyy olla puhekanavalla!", ephemeral=True)

    @app_commands.command(name="soita", description="🎵 Soita musiikkia YouTubesta")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.defer()
        if not interaction.guild.voice_client:
            if interaction.user.voice:
                await interaction.user.voice.channel.connect()
            else:
                return await interaction.followup.send("❌ Liity ensin puhekanavalle!")

        vc = interaction.guild.voice_client
        with yt_dlp.YoutubeDL(self.YDL_OPTIONS) as ydl:
            info = ydl.extract_info(f"ytsearch:{haku}", download=False)['entries'][0]
            url = info['url']
            title = info['title']
            
        source = await discord.FFmpegOpusAudio.from_probe(url, **self.FFMPEG_OPTIONS)
        vc.play(source)
        await interaction.followup.send(f"🎶 Soitetaan nyt: **{title}**")

    @app_commands.command(name="pysäytä", description="⏹️ Lopeta musiikki ja poistu")
    async def stop(self, interaction: discord.Interaction):
        if interaction.guild.voice_client:
            await interaction.guild.voice_client.disconnect()
            await interaction.response.send_message("⏹️ Musiikki lopetettu.")
        else:
            await interaction.response.send_message("❌ En ole puhekanavalla.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Musiikki(bot))