import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp
import asyncio
import collections

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Tallennetaan jonot palvelinkohtaisesti: {guild_id: [kappaleet]}
        self.queues = {}
        
        self.ydl_opts = {
            'format': 'bestaudio/best',
            'quiet': True,
            'no_warnings': True,
            'default_search': 'auto',
            'source_address': '0.0.0.0',
            'noplaylist': True
        }
        
        self.ffmpeg_opts = {
            'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
            'options': '-vn'
        }

    def check_queue(self, interaction, guild_id):
        """Tarkistaa onko jonossa lisää kappaleita ja soittaa seuraavan."""
        if guild_id in self.queues and self.queues[guild_id]:
            next_song = self.queues[guild_id].pop(0)
            vc = interaction.guild.voice_client
            
            if vc:
                source = discord.FFmpegOpusAudio(next_song['url'], **self.ffmpeg_opts)
                vc.play(source, after=lambda e: self.check_queue(interaction, guild_id))
                
                # Lähetetään ilmoitus kanavalle (tämä vaatii pienen kikan asynkronisuuden vuoksi)
                coro = interaction.channel.send(f"🎶 Seuraavana vuorossa: **{next_song['title']}**")
                fut = asyncio.run_coroutine_thread_threadsafe(coro, self.bot.loop)
                try:
                    fut.result()
                except:
                    pass

    @app_commands.command(name="soita", description="🎵 Soita musiikkia tai lisää jonoon")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.defer(thinking=True)
        
        if not interaction.user.voice:
            return await interaction.followup.send("❌ Liity ensin puhekanavalle!")

        vc = interaction.guild.voice_client
        if not vc:
            vc = await interaction.user.voice.channel.connect()

        # Haku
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
                    'link': entry.get('webpage_url', ''),
                    'user': interaction.user.display_name
                }
        except Exception as e:
            return await interaction.followup.send(f"❌ Virhe haussa: {e}")

        # Jonologiikka
        guild_id = interaction.guild_id
        if guild_id not in self.queues:
            self.queues[guild_id] = []

        if vc.is_playing() or vc.is_paused():
            self.queues[guild_id].append(song_data)
            await interaction.followup.send(f"📝 Lisätty jonoon sijalle **{len(self.queues[guild_id])}**: **{song_data['title']}**")
        else:
            source = await discord.FFmpegOpusAudio.from_probe(song_data['url'], **self.ffmpeg_opts)
            vc.play(source, after=lambda e: self.check_queue(interaction, guild_id))
            await interaction.followup.send(f"🎶 Nyt toistetaan: **{song_data['title']}**")

    @app_commands.command(name="jono", description="📜 Näytä nykyinen musiikkijono")
    async def show_queue(self, interaction: discord.Interaction):
        guild_id = interaction.guild_id
        if guild_id not in self.queues or not self.queues[guild_id]:
            return await interaction.response.send_message("Empty... Jono on tyhjä! Lisää musiikkia `/soita` komennolla.")

        description = ""
        for i, song in enumerate(self.queues[guild_id][:10], 1):
            description += f"**{i}.** {song['title']} (Lisääjä: {song['user']})\n"

        embed = discord.Embed(title="📜 Musiikkijono", description=description, color=0x3498db)
        if len(self.queues[guild_id]) > 10:
            embed.set_footer(text=f"Ja {len(self.queues[guild_id]) - 10} muuta kappaletta...")
            
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="skip", description="⏭️ Hyppää seuraavaan kappaleeseen")
    async def skip(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if vc and vc.is_playing():
            vc.stop() # Tämä laukaisee automaattisesti check_queue:n 'after'-parametrin kautta
            await interaction.response.send_message("⏭️ Kappale ohitettu!")
        else:
            await interaction.response.send_message("❌ Mitään ei toisteta juuri nyt.", ephemeral=True)

    @app_commands.command(name="pysäytä", description="🛑 Tyhjennä jono ja poistu")
    async def stop(self, interaction: discord.Interaction):
        guild_id = interaction.guild_id
        if guild_id in self.queues:
            self.queues[guild_id] = [] # Tyhjennetään jono
            
        vc = interaction.guild.voice_client
        if vc:
            await vc.disconnect()
            await interaction.response.send_message("🛑 Toisto lopetettu, jono tyhjennetty ja kanavalta poistuttu.")
        else:
            await interaction.response.send_message("❌ En ole puhekanavalla.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
