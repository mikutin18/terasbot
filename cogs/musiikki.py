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
    'no_warnings': True,
    'default_search': 'ytsearch',
    'source_address': '0.0.0.0', # Estää joitakin IPv6-ongelmia
}

FFMPEG_OPTIONS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn',
}

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.queues = {} # Palvelinkohtaiset jonot: {guild_id: [(url, title), ...]}

    def check_queue(self, interaction, guild_id):
        """Tarkistaa onko jonossa lisää biisejä ja soittaa ne."""
        if guild_id in self.queues and self.queues[guild_id]:
            next_song = self.queues[guild_id].pop(0)
            url, title = next_song
            
            vc = interaction.guild.voice_client
            if vc:
                vc.play(discord.FFmpegPCMAudio(url, **FFMPEG_OPTIONS), 
                        after=lambda e: self.check_queue(interaction, guild_id))
                # Huom: interaction.followup ei välttämättä toimi tässä enää kauan jälkeenpäin
        
    @app_commands.command(name="soita", description="Soita musiikkia YouTubesta")
    async def soita(self, interaction: discord.Interaction, hakusana: str):
        await interaction.response.defer()
        
        # Tarkistetaan äänikanava
        if not interaction.user.voice:
            return await interaction.followup.send("❌ Sinun täytyy olla äänikanavalla!", ephemeral=True)
        
        channel = interaction.user.voice.channel
        
        # Yhdistetään tai siirrytään
        if interaction.guild.voice_client:
            vc = interaction.guild.voice_client
            if vc.channel != channel:
                await vc.move_to(channel)
        else:
            vc = await channel.connect()

        # Haetaan biisin tiedot
        try:
            with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
                info = ydl.extract_info(f"ytsearch:{hakusana}", download=False)
                if 'entries' in info and len(info['entries']) > 0:
                    entry = info['entries'][0]
                    url = entry['url']
                    title = entry['title']
                else:
                    return await interaction.followup.send("❌ Mitään ei löytynyt.")
        except Exception as e:
            return await interaction.followup.send(f"❌ Virhe haussa: {e}")

        # Soitetaan tai lisätään jonoon
        guild_id = interaction.guild.id
        if vc.is_playing() or vc.is_paused():
            if guild_id not in self.queues:
                self.queues[guild_id] = []
            self.queues[guild_id].append((url, title))
            await interaction.followup.send(f"➕ Lisätty jonoon: **{title}**")
        else:
            vc.play(discord.FFmpegPCMAudio(url, **FFMPEG_OPTIONS), 
                    after=lambda e: self.check_queue(interaction, guild_id))
            await interaction.followup.send(f"🎶 Soitetaan nyt: **{title}**")

    @app_commands.command(name="pysayta", description="Pysäytä musiikki ja tyhjennä jono")
    async def pysayta(self, interaction: discord.Interaction):
        guild_id = interaction.guild.id
        if guild_id in self.queues:
            self.queues[guild_id] = []
            
        if interaction.guild.voice_client:
            interaction.guild.voice_client.stop()
            await interaction.response.send_message("⏹️ Musiikki pysäytetty ja jono tyhjennetty.")
        else:
            await interaction.response.send_message("❌ Botti ei ole äänikanavalla.", ephemeral=True)

    @app_commands.command(name="ohita", description="Ohita nykyinen biisi")
    async def ohita(self, interaction: discord.Interaction):
        if interaction.guild.voice_client and interaction.guild.voice_client.is_playing():
            interaction.guild.voice_client.stop() # check_queue hoitaa loput 'after'-argumentin kautta
            await interaction.response.send_message("⏭️ Biisi ohitettu.")
        else:
            await interaction.response.send_message("❌ Mitään ei ole soitossa.", ephemeral=True)

    @app_commands.command(name="poistu", description="Botti poistuu äänikanavalta")
    async def poistu(self, interaction: discord.Interaction):
        if interaction.guild.voice_client:
            await interaction.guild.voice_client.disconnect()
            self.queues[interaction.guild.id] = []
            await interaction.response.send_message("👋 Heippa!")
        else:
            await interaction.response.send_message("❌ En ole millään kanavalla.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
