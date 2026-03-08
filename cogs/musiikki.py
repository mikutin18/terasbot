import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp
import asyncio

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # yt-dlp asetukset parasta äänenlaatua varten
        self.ydl_opts = {
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'quiet': True,
            'noplaylist': True
        }
        self.ffmpeg_opts = {
            'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
            'options': '-vn'
        }

    @app_commands.command(name="soita", description="🎵 Soita musiikkia YouTubesta")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.defer(thinking=True)
        
        # Tarkista onko käyttäjä puhekanavalla
        if not interaction.user.voice:
            return await interaction.followup.send("❌ Liity ensin puhekanavalle!")

        # Yhdistä puhekanavalle jos ei olla jo siellä
        vc = interaction.guild.voice_client
        if not vc:
            vc = await interaction.user.voice.channel.connect()

        # Hae video ja striimauslinkki
        with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
            try:
                info = ydl.extract_info(f"ytsearch:{haku}", download=False)['entries'][0]
                url = info['url']
                title = info['title']
            except Exception as e:
                return await interaction.followup.send(f"❌ Hakuvirhe: {e}")

        # Soita ääni
        if vc.is_playing():
            vc.stop()

        source = await discord.FFmpegOpusAudio.from_probe(url, **self.ffmpeg_opts)
        vc.play(source)
        
        await interaction.followup.send(f"🎶 Nyt toistetaan: **{title}**")

    @app_commands.command(name="pysäytä", description="🛑 Pysäytä musiikki ja poistu")
    async def stop(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if vc:
            await vc.disconnect()
            await interaction.response.send_message("🛑 Toisto lopetettu ja kanavalta poistuttu.")
        else:
            await interaction.response.send_message("❌ En ole puhekanavalla.")

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
