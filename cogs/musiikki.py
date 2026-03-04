import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp
import asyncio
import static_ffmpeg  # Lisätty automaattinen ffmpeg-hallinta

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Lisätään ffmpeg polkuihin automaattisesti käynnistyksessä
        static_ffmpeg.add_paths()
        
        self.FFMPEG_OPTIONS = {
            'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
            'options': '-vn'
        }
        self.YDL_OPTIONS = {
            'format': 'bestaudio/best',
            'noplaylist': 'True',
            # Lisätty tuki, jotta YouTube-haut toimivat vakaammin
            'quiet': True,
            'no_warnings': True,
            'extract_flat': 'in_playlist'
        }

    @app_commands.command(name="liity", description="🔊 Botti liittyy puhekanavallesi")
    async def join(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        if interaction.user.voice:
            channel = interaction.user.voice.channel
            try:
                if interaction.guild.voice_client:
                    await interaction.guild.voice_client.move_to(channel)
                else:
                    await channel.connect()
                await interaction.followup.send(f"✅ Liitytty kanavalle **{channel.name}**")
            except Exception as e:
                await interaction.followup.send(f"❌ Virhe liittymisessä: {e}")
        else:
            await interaction.followup.send("❌ Sinun täytyy olla puhekanavalla!", ephemeral=True)

    @app_commands.command(name="soita", description="🎵 Soita musiikkia YouTubesta")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.defer()
        
        if not interaction.guild.voice_client:
            if interaction.user.voice:
                await interaction.user.voice.channel.connect()
            else:
                return await interaction.followup.send("❌ Liity ensin puhekanavalle!")

        vc = interaction.guild.voice_client
        
        try:
            with yt_dlp.YoutubeDL(self.YDL_OPTIONS) as ydl:
                # Etsitään video
                info = ydl.extract_info(f"ytsearch:{haku}", download=False)
                if 'entries' in info:
                    video = info['entries'][0]
                else:
                    video = info
                
                url = video['url']
                title = video['title']
            
            # Luodaan äänilähde käyttäen static-ffmpeg:n tarjoamaa polkua
            source = await discord.FFmpegOpusAudio.from_probe(url, **self.FFMPEG_OPTIONS)
            
            if vc.is_playing():
                vc.stop()
                
            vc.play(source)
            await interaction.followup.send(f"🎶 Soitetaan nyt: **{title}**")
            
        except Exception as e:
            await interaction.followup.send(f"❌ Soitto epäonnistui: {e}")

    @app_commands.command(name="pysäytä", description="⏹️ Lopeta musiikki ja poistu")
    async def stop(self, interaction: discord.Interaction):
        if interaction.guild.voice_client:
            await interaction.guild.voice_client.disconnect()
            await interaction.response.send_message("⏹️ Musiikki lopetettu.")
        else:
            await interaction.response.send_message("❌ En ole puhekanavalla.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
