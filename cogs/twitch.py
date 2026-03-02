import discord
from discord.ext import commands, tasks
import aiohttp
import asyncio
from datetime import datetime

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_streams = {} # Sanakirja: {guild_id: {twitch_id, ...}}
        self.check_twitch.start()

    def cog_unload(self):
        self.check_twitch.cancel()

    async def hae_twitch_token(self):
        url = "https://id.twitch.tv/oauth2/token"
        params = {
            "client_id": self.bot.config['twitch_client_id'],
            "client_secret": self.bot.config['twitch_client_secret'],
            "grant_type": "client_credentials"
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, params=params, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("access_token")
        except Exception as e:
            print(f"Twitch Token virhe: {e}")
        return None

    async def hae_twitch_users(self, nimet):
        token = await self.hae_twitch_token()
        if not token: return []
        headers = {"Client-ID": self.bot.config['twitch_client_id'], "Authorization": f"Bearer {token}"}
        params = [("login", n) for n in nimet]
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.twitch.tv/helix/users", headers=headers, params=params) as resp:
                data = await resp.json()
                return data.get("data", [])

    @tasks.loop(minutes=2)
    async def check_twitch(self):
        token = await self.hae_twitch_token()
        if not token: return

        # Käydään läpi kaikki killat, joilla on asetettu ilmoituskanava
        cursor = self.bot.db.guild_settings.find({"twitch_channel_id": {"$exists": True}})
        guilds = await cursor.to_list(length=1000)

        for g_data in guilds:
            guild_id = g_data["guild_id"]
            target_channel_id = g_data["twitch_channel_id"]
            
            # Haetaan tämän killan seurattavat kanavat
            s_cursor = self.bot.twitch_col.find({"guild_id": guild_id})
            seurattavat = await s_cursor.to_list(length=100)
            
            if not seurattavat: continue
            
            twitch_ids = [s['twitch_id'] for s in seurattavat]
            headers = {"Client-ID": self.bot.config['twitch_client_id'], "Authorization": f"Bearer {token}"}
            url = f"https://api.twitch.tv/helix/streams?{'&'.join([f'user_id={tid}' for tid in twitch_ids])}"

            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        streams = data.get("data", [])
                        current_live_ids = {s['user_id'] for s in streams}

                        if guild_id not in self.active_streams:
                            self.active_streams[guild_id] = set()

                        for stream in streams:
                            s_id = stream['user_id']
                            if s_id not in self.active_streams[guild_id]:
                                await self.laheta_ilmoitus(stream, target_channel_id)
                                self.active_streams[guild_id].add(s_id)

                        # Siivotaan lopettaneet
                        self.active_streams[guild_id] = {sid for sid in self.active_streams[guild_id] if sid in current_live_ids}

    async def laheta_ilmoitus(self, stream, channel_id):
        kanava = self.bot.get_channel(int(channel_id))
        if not kanava: return

        embed = discord.Embed(
            title=f"🔴 {stream['user_name']} on LIVE!",
            description=f"**{stream['title']}**\nKategoria: {stream['game_name']}",
            url=f"https://twitch.tv/{stream['user_login']}",
            color=0x9146FF
        )
        thumb = stream['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
        embed.set_image(url=thumb)
        await kanava.send(content=f"**{stream['user_name']}** aloitti striimin! @everyone", embed=embed)

    @check_twitch.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Twitch(bot))
