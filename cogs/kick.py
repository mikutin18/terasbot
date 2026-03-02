import discord
from discord.ext import commands, tasks
import aiohttp
import asyncio
from datetime import datetime

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_streams = {} # {guild_id: {kick_username, ...}}
        self.check_kick.start()

    def cog_unload(self):
        self.check_kick.cancel()

    async def hae_kick_tiedot(self, username):
        """Hakee kanavan tiedot Kickin API:sta."""
        url = f"https://kick.com/api/v1/channels/{username}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=10) as resp:
                    if resp.status == 200:
                        return await resp.json()
        except Exception as e:
            print(f"Kick API virhe ({username}): {e}")
        return None

    @tasks.loop(minutes=2)
    async def check_kick(self):
        # Haetaan killat, joilla on Kick-ilmoituskanava asetettu
        cursor = self.bot.db.guild_settings.find({"kick_channel_id": {"$exists": True}})
        guilds = await cursor.to_list(length=1000)

        for g_data in guilds:
            guild_id = g_data["guild_id"]
            channel_id = g_data["kick_channel_id"]
            
            # Haetaan tämän killan seurattavat Kick-kanavat
            # Oletetaan että ne on tallennettu kokoelmaan 'kick_col'
            s_cursor = self.bot.db.kick_col.find({"guild_id": guild_id})
            seurattavat = await s_cursor.to_list(length=100)
            
            if not seurattavat: continue
            
            current_live_names = set()

            for s in seurattavat:
                username = s['nimi']
                data = await self.hae_kick_tiedot(username)
                
                if data and data.get("livestream"):
                    current_live_names.add(username)
                    
                    if guild_id not in self.active_streams:
                        self.active_streams[guild_id] = set()

                    if username not in self.active_streams[guild_id]:
                        await self.laheta_ilmoitus(data, channel_id)
                        self.active_streams[guild_id].add(username)

            # Siivotaan ne jotka lopettivat
            if guild_id in self.active_streams:
                self.active_streams[guild_id] = {name for name in self.active_streams[guild_id] if name in current_live_names}

    async def laheta_ilmoitus(self, data, channel_id):
        kanava = self.bot.get_channel(int(channel_id))
        if not kanava: return

        user = data.get("user", {})
        stream = data.get("livestream", {})
        
        embed = discord.Embed(
            title=f"💚 {user.get('username')} on nyt LIVE (Kick)!",
            description=f"**{stream.get('session_title')}**\nKategoria: {stream.get('categories', [{}])[0].get('name', 'Unknown')}",
            url=f"https://kick.com/{user.get('username')}",
            color=0x53FC18
        )
        
        if stream.get('thumbnail'):
            embed.set_image(url=stream['thumbnail'].get('url'))
        
        if user.get('avatar'):
            embed.set_thumbnail(url=user['avatar'])

        await kanava.send(content=f"**{user.get('username')}** aloitti striimin Kickissä! @everyone", embed=embed)

    @check_kick.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Kick(bot))
