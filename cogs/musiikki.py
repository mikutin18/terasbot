import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp
import typing
from typing import Any, Dict, List, Optional, Tuple

FFMPEG_BEFORE_OPTIONS = "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5"
FFMPEG_OPTIONS_VAL = "-vn"

class Musiikki(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.queues: Dict[int, List[Tuple[str, str]]] = {}

    async def extract_song_info(self, query: str) -> Optional[Dict[str, Any]]:
        def _extract() -> Any:
            ydl_opts = {
                'format': 'bestaudio/best',
                'noplaylist': True,
                'quiet': True,
            }
            with yt_dlp.YoutubeDL(typing.cast(Any, ydl_opts)) as ydl:
                target = query if query.startswith(("http://", "https://")) else f"ytsearch:{query}"
                return ydl.extract_info(target, download=False)
        
        info = await self.bot.loop.run_in_executor(None, _extract)
        if not info:
            return None
            
        data = info.get('entries', [info])[0]
        return typing.cast(Dict[str, Any], data)

    async def async_play_next(self, guild_id: int, vc: discord.VoiceClient, channel: discord.TextChannel):
        if not self.queues.get(guild_id):
            return

        query, title = self.queues[guild_id].pop(0)
        try:
            entry = await self.extract_song_info(query)
            url = entry.get('url') if entry and isinstance(entry.get('url'), str) else None
            
            if url:
                source = discord.FFmpegPCMAudio(
                    source=url,
                    before_options=FFMPEG_BEFORE_OPTIONS,
                    options=FFMPEG_OPTIONS_VAL
                )
                vc.play(source, after=lambda e: self.bot.loop.create_task(self.async_play_next(guild_id, vc, channel)))
                await channel.send(f"🎵 Nyt soi: **{title}**")
        except Exception as e:
            print(f"❌ Virhe jonossa: {e}")

    @app_commands.command(name="soita", description="Soita musiikkia YouTubesta")
    async def soita(self, interaction: discord.Interaction, hakusana: str):
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            return

        await interaction.response.defer()
        
        if not interaction.user.voice or not interaction.user.voice.channel:
            return await interaction.followup.send("❌ Mene ääniyhteyteen ensin.", ephemeral=True)
        
        channel = interaction.user.voice.channel
        vc = interaction.guild.voice_client

        if vc and isinstance(vc, discord.VoiceClient):
            await vc.move_to(channel)
        else:
            vc = await channel.connect() # type: ignore

        entry = await self.extract_song_info(hakusana)
        if not entry:
            return await interaction.followup.send("❌ En löytänyt mitään.")
            
        guild_id = interaction.guild.id
        title = entry.get('title', 'Tuntematon')
        self.queues.setdefault(guild_id, []).append((entry.get('webpage_url', hakusana), title))

        if not vc.is_playing():
            text_ch = interaction.channel
            if isinstance(text_ch, discord.TextChannel):
                await self.async_play_next(guild_id, vc, text_ch)
            else:
                await interaction.followup.send(f"🎶 Lisätty jonoon: {title}")
        else:
            await interaction.followup.send(f"➕ Lisätty jonoon: {title}")

async def setup(bot: commands.Bot):
    await bot.add_cog(Musiikki(bot))