import discord
from discord.ext import commands, tasks
import aiohttp
import os
import asyncio

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.twitch_check.start()
        # Twitch API tunnukset .env tiedostosta tai suoraan (client_id ja secret)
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

        # Haetaan seurattavat striimaajat
        streamers = await self.bot.db.streamers.find().to_list(length=100)
        
        # Haetaan kanava-asetus
        config = await self.bot.config_col.find_one({"guild_id": {"$exists": True}})
        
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
                api_url = f"https://api.twitch.tv/helix/streams?user_login={name}"
                
                async with session.get(api_url, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        streams = data.get("data", [])

                        if streams: # STRIIMAAJA ON LIVE
                            if not streamer.get("is_live", False):
                                stream_data = streams[0]
                                embed = discord.Embed(
                                    title=f"💜 {name} on nyt livenä!",
                                    description=f"**Peli:** {stream_data['game_name']}\n**Otsikko:** {stream_data['title']}",
                                    url=f"https://twitch.tv/{name}",
                                    color=0x6441a5
                                )
                                thumb = stream_data['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                embed.set_image(url=thumb)
                                
                                msg = await channel.send(content=f"🔔 **{name}** aloitti striimin!", embed=embed)
                                
                                await self.bot.db.streamers.update_one(
                                    {"name": name},
                                    {"$set": {"is_live": True, "last_msg_id": msg.id}}
                                )
                        
                        else: # STRIIMAAJA ON OFFLINE
                            if streamer.get("is_live", False):
                                msg_id = streamer.get("last_msg_id")
                                if msg_id:
                                    try:
                                        old_msg = await channel.fetch_message(msg_id)
                                        await old_msg.delete()
                                        print(f"🗑️ Poistettu offline-ilmoitus: {name}")
                                    except Exception:
                                        pass

                                await self.bot.db.streamers.update_one(
                                    {"name": name},
                                    {"$set": {"is_live": False, "last_msg_id": None}}
                                )

    @twitch_check.before_loop
    async def before_twitch_check(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Twitch(bot))
