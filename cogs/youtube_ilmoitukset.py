import os
import aiohttp
import discord
from discord.ext import tasks, commands

class YoutubeIlmoitukset(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.api_key = os.getenv("YOUTUBE_API_KEY")
        self.config_col = self.bot.db["configs"]
        self.check_youtube.start()

    def cog_unload(self):
        self.check_youtube.cancel()

    @tasks.loop(minutes=10)
    async def check_youtube(self):
        cursor = self.config_col.find({"youtube_channels": {"$exists": True, "$not": {"$size": 0}}})
        
        async for config in cursor:
            guild_id = config.get("guild_id")
            channel_id_to_post = config.get("youtube_ilmoitus_kanava")
            
            if not channel_id_to_post:
                continue

            for yt_channel_id in config.get("youtube_channels", []):
                video = await self.get_latest_video(yt_channel_id)
                
                if video:
                    video_id = video['snippet']['resourceId']['videoId']
                    last_videos = config.get("last_youtube_videos", {})
                    last_video = last_videos.get(yt_channel_id)

                    if video_id != last_video:
                        kanava = self.bot.get_channel(int(channel_id_to_post))
                        if not kanava:
                            try:
                                kanava = await self.bot.fetch_channel(int(channel_id_to_post))
                            except discord.HTTPException:
                                continue
                        
                        if kanava:
                            video_title = video['snippet'].get('title', 'Uusi video')
                            url = f"https://www.youtube.com/watch?v={video_id}"
                            
                            await kanava.send(f"🎬 **Uusi video julkaistu!**\n**{video_title}**\n{url}")
                            
                            await self.config_col.update_one(
                                {"guild_id": str(guild_id)},
                                {"$set": {f"last_youtube_videos.{yt_channel_id}": video_id}}
                            )

    async def get_latest_video(self, channel_id):
        if not channel_id.startswith("UC"):
            return None
            
        uploads_playlist_id = "UU" + channel_id[2:]
        url = f"https://www.googleapis.com/api/youtube/v3/playlistItems?key={self.api_key}&playlistId={uploads_playlist_id}&part=snippet&maxResults=1"
        
        session = getattr(self.bot, "aiohttp_session", None)
        ctx_managed = False
        if not session:
            session = aiohttp.ClientSession()
            ctx_managed = True

        try:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("items"):
                        return data["items"][0]
                elif resp.status == 403:
                    print("❌ YouTube API -virhe: Kiintiö täynnä tai virheellinen avain.")
                return None
        except Exception as e:
            print(f"Virhe YouTube-haussa kanavalle {channel_id}: {e}")
            return None
        finally:
            if ctx_managed and session:
                await session.close()

    @check_youtube.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(YoutubeIlmoitukset(bot))