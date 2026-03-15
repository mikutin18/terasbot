import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp
import asyncio
import datetime

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.queues = {}
        
        self.ydl_opts = {
            'format': 'bestaudio/best',
            'quiet': True,
            'no_warnings': True,
            'default_search': 'auto',
            'source_address': '0.0.0.0',
            'noplaylist': True,
        }
        
        self.ffmpeg_opts = {
            'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
            'options': '-vn'
        }

    async def paivita_status(self, kappale_nimi=None):
        """Päivittää botin Discordin 'Listening' -tilan."""
        if kappale_nimi:
            # Asetetaan tilaksi "Listening to [Kappale]"
            await self.bot.change_presence(
                activity=discord.Activity(
                    type=discord.ActivityType.listening, 
                    name=kappale_nimi
                )
            )
        else:
            # Palautetaan oletustila (esim. tyhjä tai yleinen tila)
            await self.bot.change_presence(
                activity=discord.Activity(
                    type=discord.ActivityType.watching, 
                    name="Render Pro | /kysy"
                )
            )

    def check_queue(self, interaction, guild_id):
        """Tarkistaa jonon ja soittaa seuraavan."""
        if guild_id in self.queues and self.queues[guild_id]:
            next_song = self.queues[guild_id].pop(0)
            vc = interaction.guild.voice_client
            
            if vc:
                source = discord.FFmpegOpusAudio(next_song['url'], **self.ffmpeg_opts)
                vc.play(source, after=lambda e: self.check_queue(interaction, guild_id))
                
                # Päivitetään status seuraavalle kappaleelle
                asyncio.run_coroutine_thread_threadsafe(
                    self.paivita_status(next_song['title']), 
                    self.bot.loop
                )
                
                coro = interaction.channel.send(f"🎶 Seuraavana: **{next_song['title']}**")
                asyncio.run_coroutine_thread_threadsafe(coro, self.bot.loop)
        else:
            # Jono tyhjä -> nollataan status
            asyncio.run_coroutine_thread_threadsafe(
                self.paivita_status(None), 
                self.bot.loop
            )

    @app_commands.command(name="soita", description="🎵 Soita musiikkia ja päivitä status")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.defer(thinking=True)
        
        if not interaction.user.voice:
            return await interaction.followup.send("❌ Liity puhekanavalle!")

        vc = interaction.guild.voice_client
        if not vc:
            vc = await interaction.user.voice.channel.connect()

        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = await self.bot.loop.run_in_executor(
                    None, lambda: ydl.extract_info(f"ytsearch:{haku}", download=False)
                )
                entry = info['entries'][0]
                song_data = {
                    'url': entry['url'],
                    'title': entry['title'],
                    'user': interaction.user.display_name
                }
        except Exception as e:
            return await interaction.followup.send(f"❌ Virhe: {e}")

        guild_id = interaction.guild_id
        if guild_id not in self.queues:
            self.queues[guild_id] = []

        if vc.is_playing() or vc.is_paused():
            self.queues[guild_id].append(song_data)
            await interaction.followup.send(f"📝 Lisätty jonoon: **{song_data['title']}**")
        else:
            source = await discord.FFmpegOpusAudio.from_probe(song_data['url'], **self.ffmpeg_opts)
            vc.play(source, after=lambda e: self.check_queue(interaction, guild_id))
            
            # Päivitetään status heti
            await self.paivita_status(song_data['title'])
            await interaction.followup.send(f"🎶 Nyt toistetaan: **{song_data['title']}**")

    @app_commands.command(name="pysayta", description="🛑 Lopeta ja nollaa status")
    async def stop(self, interaction: discord.Interaction):
        self.queues[interaction.guild_id] = []
        vc = interaction.guild.voice_client
        if vc:
            await vc.disconnect()
            await self.paivita_status(None) # Nollataan tila
            await interaction.response.send_message("🛑 Toisto lopetettu.")
        else:
            await interaction.response.send_message("❌ En ole kanavalla.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
