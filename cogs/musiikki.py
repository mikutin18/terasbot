import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp
import asyncio
import static_ffmpeg

# --- NAPPPULAPANEELI ---
class MusicControlView(discord.ui.View):
    def __init__(self, interaction: discord.Interaction):
        super().__init__(timeout=None)
        self.interaction = interaction

    @discord.ui.button(label="⏸️ Tauko", style=discord.ButtonStyle.gray)
    async def pause_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        vc = interaction.guild.voice_client
        if vc and vc.is_playing():
            vc.pause()
            await interaction.response.send_message("⏸️ Musiikki asetettu tauolle.", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Musiikki ei ole käynnissä.", ephemeral=True)

    @discord.ui.button(label="▶️ Jatka", style=discord.ButtonStyle.green)
    async def resume_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        vc = interaction.guild.voice_client
        if vc and vc.is_paused():
            vc.resume()
            await interaction.response.send_message("▶️ Musiikki jatkuu.", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Musiikki ei ole tauolla.", ephemeral=True)

    @discord.ui.button(label="⏭️ Ohita", style=discord.ButtonStyle.blurple)
    async def skip_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        vc = interaction.guild.voice_client
        if vc and (vc.is_playing() or vc.is_paused()):
            vc.stop()
            await interaction.response.send_message("⏭️ Kappale ohitettu painikkeella.", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Mitään ei soiteta.", ephemeral=True)

    @discord.ui.button(label="⏹️ Lopeta", style=discord.ButtonStyle.red)
    async def stop_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        vc = interaction.guild.voice_client
        if vc:
            await vc.disconnect()
            await interaction.response.send_message("⏹️ Musiikki lopetettu ja botti poistunut.", ephemeral=True)
        else:
            await interaction.response.send_message("❌ En ole puhekanavalla.", ephemeral=True)

# --- MUSIIKKI COG ---
class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        static_ffmpeg.add_paths()
        
        self.FFMPEG_OPTIONS = {
            'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
            'options': '-vn'
        }
        
        self.YDL_OPTIONS = {
            'format': 'bestaudio/best',
            'noplaylist': True,
            'quiet': True,
            'no_warnings': True,
            'default_search': 'auto',
            'source_address': '0.0.0.0'
        }

    @app_commands.command(name="soita", description="🎵 Soita musiikkia ja näytä ohjauspaneeli")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.defer()
        
        if not interaction.user.voice:
            return await interaction.followup.send("❌ Liity ensin puhekanavalle!")

        if not interaction.guild.voice_client:
            await interaction.user.voice.channel.connect()

        vc = interaction.guild.voice_client
        
        try:
            with yt_dlp.YoutubeDL(self.YDL_OPTIONS) as ydl:
                info = ydl.extract_info(f"ytsearch:{haku}", download=False)
                if 'entries' in info and len(info['entries']) > 0:
                    video = info['entries'][0]
                    url = video['url']
                    title = video['title']
                    thumbnail = video.get('thumbnail')
                else:
                    return await interaction.followup.send("❌ Kappaletta ei löytynyt.")
            
            source = await discord.FFmpegOpusAudio.from_probe(url, **self.FFMPEG_OPTIONS)
            
            if vc.is_playing():
                vc.stop()
                
            vc.play(source)

            # --- LUODAAN TYYLIKÄS EMBED JA PANEELI ---
            embed = discord.Embed(title="🎶 Nyt soitetaan", description=f"**{title}**", color=0x1DB954)
            if thumbnail:
                embed.set_thumbnail(url=thumbnail)
            embed.set_footer(text=f"Pyytäjä: {interaction.user.display_name}")

            view = MusicControlView(interaction)
            await interaction.followup.send(embed=embed, view=view)
            
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe soitossa.")

    @app_commands.command(name="ohita", description="⏭️ Ohita nykyinen kappale")
    async def skip(self, interaction: discord.Interaction):
        if interaction.guild.voice_client and interaction.guild.voice_client.is_playing():
            interaction.guild.voice_client.stop()
            await interaction.response.send_message("⏭️ Kappale ohitettu.")
        else:
            await interaction.response.send_message("❌ Mitään ei soiteta.", ephemeral=True)

    @app_commands.command(name="jono", description="📜 Näytä nykyinen musiikkijono")
    async def queue(self, interaction: discord.Interaction):
        await interaction.response.send_message("📜 Jono on tällä hetkellä tyhjä.")

    @app_commands.command(name="pysäytä", description="⏹️ Lopeta musiikki ja poistu")
    async def stop(self, interaction: discord.Interaction):
        if interaction.guild.voice_client:
            await interaction.guild.voice_client.disconnect()
            await interaction.response.send_message("⏹️ Musiikki lopetettu.")
        else:
            await interaction.response.send_message("❌ En ole puhekanavalla.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
