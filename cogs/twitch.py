import discord
from discord.ext import commands, tasks
import aiohttp
import asyncio
from datetime import datetime

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_streams = set()  # Pidetään kirjaa, ketkä ovat jo livenä
        self.check_twitch.start()

    def cog_unload(self):
        self.check_twitch.cancel()

    async def hae_twitch_token(self):
        """Hakee väliaikaisen Access Tokenin Twitch API:lta."""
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
            print(f"Virhe tokenin haussa: {e}")
        return None

    async def hae_twitch_users(self, nimet):
        """Hakee Twitch-käyttäjien tiedot (ID:t) nimien perusteella."""
        token = await self.hae_twitch_token()
        if not token:
            return []
        
        headers = {
            "Client-ID": self.bot.config['twitch_client_id'],
            "Authorization": f"Bearer {token}"
        }
        params = [("login", n) for n in nimet]
        
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.twitch.tv/helix/users", headers=headers, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("data", [])
        return []

    @tasks.loop(minutes=2)
    async def check_twitch(self):
        """Pääsilmukka, joka tarkistaa onko joku seurattavista livenä."""
        token = await self.hae_twitch_token()
        if not token:
            return

        # Haetaan kaikki seurattavat kanavat tietokannasta
        cursor = self.bot.twitch_col.find({})
        seurattavat = await cursor.to_list(length=1000)
        
        if not seurattavat:
            return

        # Twitch API sallii 100 ID:tä per haku
        twitch_ids = [s['twitch_id'] for s in seurattavat]
        headers = {
            "Client-ID": self.bot.config['twitch_client_id'],
            "Authorization": f"Bearer {token}"
        }
        
        url = "https://api.twitch.tv/helix/streams"
        params = [("user_id", tid) for tid in twitch_ids]

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    streams = data.get("data", [])
                    
                    current_live_ids = {s['user_id'] for s in streams}

                    for stream in streams:
                        stream_id = stream['user_id']
                        
                        # Jos striimaaja ei ollut aiemmin listalla, lähetetään ilmoitus
                        if stream_id not in self.active_streams:
                            await self.laheta_ilmoitus(stream)
                            self.active_streams.add(stream_id)

                    # Poistetaan ne, jotka lopettivat striimin
                    self.active_streams = {sid for sid in self.active_streams if sid in current_live_ids}

    async def laheta_ilmoitus(self, stream):
        """Muotoilee ja lähettää ilmoituksen Discord-kanavalle."""
        # Etsitään mihin kiltaan/kanavalle ilmoitus kuuluu
        # (Tässä oletetaan, että ilmoituskanava on tallennettu bot.configiin tai kiltakohtaisesti)
        kanava_id = self.bot.config.get('twitch_ilmoituskanava')
        kanava = self.bot.get_channel(int(kanava_id))
        
        if not kanava:
            return

        embed = discord.Embed(
            title=f"🔴 {stream['user_name']} on nyt LIVE!",
            description=f"**{stream['title']}**\nPelataan: {stream['game_name']}",
            url=f"https://twitch.tv/{stream['user_login']}",
            color=0x9146FF,
            timestamp=datetime.utcnow()
        )
        
        # Thumbnail striimistä (koko 1280x720)
        thumb_url = stream['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
        embed.set_image(url=thumb_url)
        embed.set_footer(text="TeräsBot Twitch-vahti")

        await kanava.send(content=f"Hey! **{stream['user_name']}** aloitti striimin!", embed=embed)

    @check_twitch.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Twitch(bot))
