import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp
import asyncio
import static_ffmpeg

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        static_ffmpeg.add_paths()
        self.jonot = {} 
        
        self.FFMPEG_OPTIONS = {
            'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
            'options': '-vn'
        }
        self.YDL_OPTIONS = {
            'format': 'bestaudio/best',
            'noplaylist': True,
            'quiet': True,
            'no_warnings': True,
            'default_search': 'auto'
        }

    def tarkista_jono(self, interaction, guild_id):
        if guild_id in self.jonot and len(self.jonot[guild_id]) > 0:
            vc = interaction.guild.voice_client
            if not vc: return

            seuraava = self.jonot[guild_id].pop(0)
            source = discord.FFmpegOpusAudio.from_probe(seuraava['url'], **self.FFMPEG_OPTIONS)
            
            vc.play(source, after=lambda e: self.tarkista_jono(interaction, guild_id))
            
            # Luodaan hieno ilmoitus seuraavasta biisistä
            embed = discord.Embed(title="⏭️ Seuraavaksi vuorossa", description=f"[{seuraava['title']}]({seuraava['webpage_url']})", color=0x00ff00)
            embed.set_thumbnail(url=seuraava['thumbnail'])
            
            coro = interaction.channel.send(embed=embed)
            asyncio.run_coroutine_threadsafe(coro, self.bot.loop)
        else:
            # Jos jono on tyhjä, aloitetaan poistumisajastin (esim. 2 min)
            asyncio.run_coroutine_threadsafe(self.automaattinen_poistuminen(interaction), self.bot.loop)

    async def automaattinen_poistuminen(self, interaction):
        await asyncio.sleep(120) # Odota 2 minuuttia
        vc = interaction.guild.voice_client
        if vc and not vc.is_playing() and (interaction.guild.id not in self.jonot or len(self.jonot[interaction.guild.id]) == 0):
            await vc.disconnect()
            await interaction.channel.send("💤 Jono oli tyhjä, poistuin kanavalta säästääkseni virtaa.")

    @app_commands.command(name="soita", description="🎵 Soita musiikkia YouTubesta")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.defer()
        guild_id = interaction.guild.id

        if not interaction.guild.voice_client:
            if interaction.user.voice:
                await interaction.user.voice.channel.connect()
            else:
                return await interaction.followup.send("❌ Liity ensin puhekanavalle!")

        vc = interaction.guild.voice_client

        try:
            with yt_dlp.YoutubeDL(self.YDL_OPTIONS) as ydl:
                info = ydl.extract_info(f"ytsearch:{haku}", download=False)
                video = info['entries'][0] if 'entries' in info else info
                
                kappale = {
                    'url': video['url'], 
                    'title': video['title'],
                    'thumbnail': video.get('thumbnail'),
                    'webpage_url': video.get('webpage_url'),
                    'duration': video.get('duration')
                }

            if guild_id not in self.jonot:
                self.jonot[guild_id] = []

            if vc.is_playing() or vc.is_paused():
                self.jonot[guild_id].append(kappale)
                await interaction.followup.send(f"📝 Lisätty jonoon: **{kappale['title']}**")
            else:
                source = await discord.FFmpegOpusAudio.from_probe(kappale['url'], **self.FFMPEG_OPTIONS)
                vc.play(source, after=lambda e: self.tarkista_jono(interaction, guild_id))
                
                # Nyt soi -Embed
                embed = discord.Embed(title="🎶 Nyt soi", description=f"[{kappale['title']}]({kappale['webpage_url']})", color=0x2d55ff)
                if kappale['thumbnail']: embed.set_thumbnail(url=kappale['thumbnail'])
                embed.add_field(name="Kesto", value=f"{kappale['duration'] // 60}:{kappale['duration'] % 60:02d}" if kappale['duration'] else "Tuntematon")
                
                await interaction.followup.send(embed=embed)

        except Exception as e:
            await interaction.followup.send(f"❌ Jotain meni pieleen: {e}")

    @app_commands.command(name="ohita", description="⏭️ Ohita nykyinen kappale")
    async def skip(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if vc and vc.is_playing():
            vc.stop()
            await interaction.response.send_message("⏭️ Kappale ohitettu!")
        else:
            await interaction.response.send_message("❌ Mitään ei soi.", ephemeral=True)

    @app_commands.command(name="pysäytä", description="⏹️ Lopeta musiikki ja tyhjennä jono")
    async def stop(self, interaction: discord.Interaction):
        self.jonot[interaction.guild.id] = []
        if interaction.guild.voice_client:
            await interaction.guild.voice_client.disconnect()
            await interaction.response.send_message("⏹️ Musiikki lopetettu.")
        else:
            await interaction.response.send_message("❌ En ole kanavalla.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
