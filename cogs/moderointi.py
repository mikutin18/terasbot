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
        self.FFMPEG_OPTIONS = {'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5', 'options': '-vn'}
        self.YDL_OPTIONS = {'format': 'bestaudio/best', 'noplaylist': True, 'quiet': True, 'default_search': 'auto'}

    def tarkista_jono(self, interaction, guild_id):
        if guild_id in self.jonot and len(self.jonot[guild_id]) > 0:
            vc = interaction.guild.voice_client
            if not vc: return
            seuraava = self.jonot[guild_id].pop(0)
            source = discord.FFmpegOpusAudio.from_probe(seuraava['url'], **self.FFMPEG_OPTIONS)
            vc.play(source, after=lambda e: self.tarkista_jono(interaction, guild_id))
            asyncio.run_coroutine_threadsafe(interaction.channel.send(f"⏭️ Seuraavaksi: **{seuraava['title']}**"), self.bot.loop)

    @app_commands.command(name="soita", description="🎵 Soita musiikkia YouTubesta")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.defer()
        if not interaction.user.voice: return await interaction.followup.send("❌ Liity puhekanavalle!")
        if not interaction.guild.voice_client: await interaction.user.voice.channel.connect()
        
        vc = interaction.guild.voice_client
        with yt_dlp.YoutubeDL(self.YDL_OPTIONS) as ydl:
            info = ydl.extract_info(f"ytsearch:{haku}", download=False)['entries'][0]
            kappale = {'url': info['url'], 'title': info['title']}

        if vc.is_playing():
            if interaction.guild.id not in self.jonot: self.jonot[interaction.guild.id] = []
            self.jonot[interaction.guild.id].append(kappale)
            await interaction.followup.send(f"📝 Lisätty jonoon: **{kappale['title']}**")
        else:
            source = await discord.FFmpegOpusAudio.from_probe(kappale['url'], **self.FFMPEG_OPTIONS)
            vc.play(source, after=lambda e: self.tarkista_jono(interaction, interaction.guild.id))
            await interaction.followup.send(f"🎶 Nyt soi: **{kappale['title']}**")

    @app_commands.command(name="ohita", description="⏭️ Ohita kappale")
    async def skip(self, interaction: discord.Interaction):
        if interaction.guild.voice_client and interaction.guild.voice_client.is_playing():
            interaction.guild.voice_client.stop()
            await interaction.response.send_message("⏭️ Ohitettu!")

    @app_commands.command(name="pysäytä", description="⏹️ Lopeta soitto")
    async def stop(self, interaction: discord.Interaction):
        self.jonot[interaction.guild.id] = []
        if interaction.guild.voice_client:
            await interaction.guild.voice_client.disconnect()
            await interaction.response.send_message("⏹️ Lopetettu.")

    @app_commands.command(name="jono", description="📜 Näytä musiikkijono")
    async def queue(self, interaction: discord.Interaction):
        gid = interaction.guild.id
        if gid not in self.jonot or not self.jonot[gid]:
            return await interaction.response.send_message("💨 Jono on tyhjä.")
        lista = "\n".join([f"{i+1}. {k['title']}" for i, k in enumerate(self.jonot[gid][:10])])
        await interaction.response.send_message(embed=discord.Embed(title="🎶 Jono", description=lista, color=0x2d55ff))

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
