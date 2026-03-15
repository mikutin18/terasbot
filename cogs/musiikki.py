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
        
        # Optimoidut yt-dlp asetukset nopeaan hakuun
        self.ydl_opts = {
            'format': 'bestaudio/best',
            'quiet': True,
            'no_warnings': True,
            'default_search': 'auto',
            'source_address': '0.0.0.0',
            'noplaylist': True,
            'extract_flat': False,
        }
        
        # FFmpeg asetukset pätkimisen estämiseksi
        self.ffmpeg_opts = {
            'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
            'options': '-vn'
        }

    def check_queue(self, interaction, guild_id):
        """Tarkistaa jonon ja soittaa seuraavan kappaleen."""
        if guild_id in self.queues and self.queues[guild_id]:
            next_song = self.queues[guild_id].pop(0)
            vc = interaction.guild.voice_client
            
            if vc:
                try:
                    source = discord.FFmpegOpusAudio(next_song['url'], **self.ffmpeg_opts)
                    vc.play(source, after=lambda e: self.check_queue(interaction, guild_id))
                    
                    # Ilmoitus seuraavasta kappaleesta
                    coro = interaction.channel.send(f"🎶 Seuraavana vuorossa: **{next_song['title']}**")
                    asyncio.run_coroutine_thread_threadsafe(coro, self.bot.loop)
                except Exception as e:
                    print(f"❌ Musiikkivirhe: {e}")
        else:
            # Jono loppui, asetetaan tila tyhjäksi (valinnainen: poistu kanavalta 5min päästä)
            pass

    @app_commands.command(name="soita", description="🎵 Soita musiikkia tai lisää jonoon")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.defer(thinking=True)
        
        if not interaction.user.voice:
            return await interaction.followup.send("❌ Sinun on oltava puhekanavalla soittaaksesi musiikkia!")

        # Yhdistetään jos ei jo olla
        vc = interaction.guild.voice_client
        if not vc:
            vc = await interaction.user.voice.channel.connect()

        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = await self.bot.loop.run_in_executor(
                    None, lambda: ydl.extract_info(f"ytsearch:{haku}", download=False)
                )
                if not info or 'entries' not in info or not info['entries']:
                    return await interaction.followup.send("❌ Kappaletta ei löytynyt.")
                
                entry = info['entries'][0]
                song_data = {
                    'url': entry['url'],
                    'title': entry['title'],
                    'thumbnail': entry.get('thumbnail'),
                    'duration': str(datetime.timedelta(seconds=entry.get('duration', 0))),
                    'user': interaction.user.display_name
                }
        except Exception as e:
            return await interaction.followup.send(f"❌ Virhe haussa: {e}")

        guild_id = interaction.guild_id
        if guild_id not in self.queues:
            self.queues[guild_id] = []

        if vc.is_playing() or vc.is_paused():
            self.queues[guild_id].append(song_data)
            embed = discord.Embed(
                title="📝 Lisätty jonoon", 
                description=f"**{song_data['title']}**", 
                color=0xf1c40f
            )
            embed.set_footer(text=f"Sijalla {len(self.queues[guild_id])}")
            await interaction.followup.send(embed=embed)
        else:
            try:
                source = await discord.FFmpegOpusAudio.from_probe(song_data['url'], **self.ffmpeg_opts)
                vc.play(source, after=lambda e: self.check_queue(interaction, guild_id))
                
                embed = discord.Embed(
                    title="🎶 Nyt toistetaan", 
                    description=f"**[{song_data['title']}]({entry.get('webpage_url')})**", 
                    color=0x2ecc71
                )
                embed.add_field(name="Kesto", value=song_data['duration'], inline=True)
                embed.add_field(name="Lisääjä", value=song_data['user'], inline=True)
                if song_data['thumbnail']:
                    embed.set_thumbnail(url=song_data['thumbnail'])
                
                await interaction.followup.send(embed=embed)
            except Exception as e:
                await interaction.followup.send(f"❌ Toistovirhe: {e}")

    @app_commands.command(name="jono", description="📜 Näytä nykyinen musiikkijono")
    async def show_queue(self, interaction: discord.Interaction):
        guild_id = interaction.guild_id
        vc = interaction.guild.voice_client
        
        if not vc or (not vc.is_playing() and (guild_id not in self.queues or not self.queues[guild_id])):
            return await interaction.response.send_message("Empty... Jono on tyhjä!", ephemeral=True)

        description = ""
        if guild_id in self.queues:
            for i, song in enumerate(self.queues[guild_id][:10], 1):
                description += f"**{i}.** {song['title']} \n"

        embed = discord.Embed(
            title="📜 Musiikkijono", 
            description=description or "Ei seuraavia kappaleita.", 
            color=0x3498db
        )
        if guild_id in self.queues and len(self.queues[guild_id]) > 10:
            embed.set_footer(text=f"Ja {len(self.queues[guild_id]) - 10} muuta kappaletta...")
            
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="skip", description="⏭️ Hyppää seuraavaan kappaleeseen")
    async def skip(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if vc and (vc.is_playing() or vc.is_paused()):
            vc.stop()
            await interaction.response.send_message("⏭️ Kappale ohitettu!")
        else:
            await interaction.response.send_message("❌ Mitään ei toisteta juuri nyt.", ephemeral=True)

    @app_commands.command(name="pysayta", description="🛑 Tyhjennä jono ja poistu")
    async def stop(self, interaction: discord.Interaction):
        guild_id = interaction.guild_id
        if guild_id in self.queues:
            self.queues[guild_id] = []
            
        vc = interaction.guild.voice_client
        if vc:
            await vc.disconnect()
            await interaction.response.send_message("🛑 Toisto lopetettu ja kanavalta poistuttu.")
        else:
            await interaction.response.send_message("❌ En ole puhekanavalla.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
