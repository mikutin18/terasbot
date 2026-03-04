import discord
from discord.ext import commands, tasks
import aiohttp
import os
from datetime import datetime

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.twitch_check.start()
        # Twitch API tunnukset .env tiedostosta
        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None

    async def get_access_token(self):
        url = f"https://id.twitch.tv/oauth2/token?client_id={self.client_id}&client_secret={self.client_secret}&grant_type=client_credentials"
        async with aiohttp.ClientSession() as session:
            async with session.post(url) as resp:
                data = await resp.json()
                self.access_token = data.get("access_token")

    @tasks.loop(minutes=2)
    async def twitch_check(self):
        if not self.access_token:
            await self.get_access_token()

        # Haetaan kaikki seurattavat striimaajat tietokannasta
        streamers = await self.bot.db.streamers.find().to_list(length=100)
        # Haetaan kanava-asetus (mihin viestit lähetetään)
        config = await self.bot.config_col.find_one({"type": "channels"})
        
        if not config or "twitch_channel_id" not in config:
            return

        target_channel_id = int(config["twitch_channel_id"])
        channel = self.bot.get_channel(target_channel_id)
        if not channel:
            return

        headers = {
            "Client-ID": self.client_id,
            "Authorization": f"Bearer {self.access_token}"
        }

        async with aiohttp.ClientSession() as session:
            for streamer in streamers:
                name = streamer['name']
                url = f"https://api.twitch.tv/helix/streams?user_login={name}"
                
                async with session.get(url, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        streams = data.get("data", [])

                        if streams: # STRIIMAAJA ON LIVE
                            if not streamer.get("is_live", False):
                                # Lähetetään ilmoitus
                                stream_data = streams[0]
                                embed = discord.Embed(
                                    title=f"💜 {name} on nyt livenä!",
                                    description=f"**Peli:** {stream_data['game_name']}\n**Otsikko:** {stream_data['title']}",
                                    url=f"
