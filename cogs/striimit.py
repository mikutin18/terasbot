import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
import asyncio
import datetime

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None
        self.sent_notifications = {}
        self.twitch_loop.start()

    async def get_access_token(self):
        url = "https://id.twitch.tv/oauth2/token"
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "client_credentials"
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=data) as resp:
                if resp.status == 200:
                    res_json = await resp.json()
                    self.access_token = res_json.get("access_token")

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        await self.bot.wait_until_ready()
        if not self.access_token: await self.get_access_token()
        if not hasattr(self.bot, 'config_col'): return

        cursor = self.bot.config_col.find({"twitch_users": {"$exists": True, "$not": {"$size": 0}}})
        
        async with aiohttp.ClientSession() as session:
            async for config in cursor:
                guild_id = config["guild_id"]
                channel_id = config.get("twitch_channel")
                if not channel_id: continue
                
                channel = self.bot.get_channel(int(channel_id))
                if not channel: continue

                headers = {"Client-ID": self.client_id, "Authorization": f"Bearer {self.access_token}"}
                users = config.get("twitch_users", [])
                
                # Twitch API sallii useita käyttäjiä yhdellä haulla
                query = "&user_login=".join(users)
                api_url = f"https://api.twitch.tv/helix/streams?user_login={query}"

                async with session.get(api_url, headers=headers) as resp:
                    if resp.status == 401:
                        self.access_token = None
                        continue
                    
                    if resp.status == 200:
                        data = await resp.json()
                        active_streams = {s['user_login'].lower(): s for s in data.get("data", [])}
                        
                        for user in users:
                            key = f"{guild_id}:{user.lower()}"
                            if user.lower() in active_streams:
                                s = active_streams[user.lower()]
                                if key not in self.sent_notifications or self.sent_notifications[key]['id'] != s['id']:
                                    # Generoi hype-teksti AI:lla
                                    hype = f"🔥 **{s['user_name']}** on nyt livenä!"
                                    embed = discord.Embed(title=hype, url=f"https://twitch.tv/{user}", color=0x6441a5)
                                    embed.add_field(name="Peli", value=s['game_name'], inline=True)
                                    embed.add_field(name="Katsojat", value=str(s['viewer_count']), inline=True)
                                    t_url = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                    embed.set_image(url=f"{t_url}?t={int(datetime.datetime.now().timestamp())}")
                                    
                                    await channel.send(embed=embed)
                                    self.sent_notifications[key] = {'id': s['id'], 'start': datetime.datetime.now(datetime.timezone.utc)}
                            elif key in self.sent_notifications:
                                # Striimi loppui
                                self.sent_notifications.pop(key)

async def setup(bot):
    await bot.add_cog(Striimit(bot))
