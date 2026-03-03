import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import asyncio
import os

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None
        self.active_streams = {} # {guild_id: set(twitch_names)}
        
        self.check_twitch.start()

    def cog_unload(self):
        self.check_twitch.cancel()

    async def get_access_token(self):
        """Hakee Twitch API Access Tokenin OAuth2-protokollalla."""
        if not self.client_id or not self.client_secret:
            return None

        url = f"https://id.twitch.tv/oauth2/token?client_id={self.client_id}&client_secret={self.client_secret}&grant_type=client_credentials"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        self.access_token = data['access_token']
                        return self.access_token
        except Exception as e:
            print(f"⚠️ Twitch Token-virhe: {e}")
        return None

    async def hae_twitch_tiedot(self, usernames):
        """Hakee striimitiedot Twitch API:sta."""
        if not self.access_token:
            await self.get_access_token()
        
        if not self.access_token: return []

        url = "https://api.twitch.tv/helix/streams"
        params = [("user_login", name) for name in usernames]
        headers = {
            "Client-ID": self.client_id,
            "Authorization": f"Bearer {self.access_token}"
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, params=params) as resp:
                    if resp.status == 401: # Token vanhentunut
                        await self.get_access_token()
                        return await self.hae_twitch_tiedot(usernames)
                    
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("data", [])
        except Exception as e:
            print(f"⚠️ Twitch API-haku epäonnistui: {e}")
        return []

    @tasks.loop(minutes=2)
    async def check_twitch(self):
        """Tarkistaa kunkin palvelimen seurattavat striimaajat."""
        if not self.client_id: return

        # Haetaan killat, joilla on asetettu Twitch-ilmoituskanava
        cursor = self.bot.config_col.find({"twitch_channel_id": {"$exists": True}})
        guilds = await cursor.to_list(length=1000)

        for g_data in guilds:
            guild_id = g_data["guild_id"]
            channel_id = g_data["twitch_channel_id"]
            
            s_cursor = self.bot.db.twitch_col.find({"guild_id": guild_id})
            seurattavat = await s_cursor.to_list(length=100)
            
            if not seurattavat: continue
            
            nimet = [s['nimi'] for s in seurattavat]
            live_data = await self.hae_twitch_tiedot(nimet)
            
            current_live_names = set()
            if guild_id not in self.active_streams:
                self.active_streams[guild_id] = set()

            for stream in live_data:
                username = stream['user_login'].lower()
                current_live_names.add(username)

                # Jos striimaaja ei ollut aiemmin merkattu liveksi, lähetetään ilmoitus
                if username not in self.active_streams[guild_id]:
                    await self.laheta_ilmoitus(stream, channel_id)
                    self.active_streams[guild_id].add(username)

            # Siivotaan lopettaneet striimaajat välimuistista
            self.active_streams[guild_id] = {n for n in self.active_streams[guild_id] if n in current_live_names}

    async def laheta_ilmoitus(self, stream, channel_id):
        kanava = self.bot.get_channel(int(channel_id))
        if not kanava: return

        username = stream['user_name']
        title = stream['title']
        game = stream['game_name']
        
        embed = discord.Embed(
            title=f"💜 {username} on nyt LIVE!",
            description=f"**{title}**\n\n**Peli:** {game}",
            url=f"https://twitch.tv/{stream['user_login']}",
            color=0x6441a5
        )
        
        thumb = stream['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
        embed.set_image(url=thumb)
        embed.set_footer(text="TeräsBot • Twitch Monitori")

        await kanava.send(content=f"🎮 **{username}** aloitti striimin! @everyone", embed=embed)

    # --- KOMENNOT ---

    @app_commands.command(name="twitch_lisaa", description="➕ Lisää Twitch-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_lisaa(self, interaction: discord.Interaction, kayttaja: str):
        kayttaja = kayttaja.lower().strip()
        await self.bot.db.twitch_col.update_one(
            {"guild_id": interaction.guild.id, "nimi": kayttaja},
            {"$set": {"nimi": kayttaja}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ `{kayttaja}` lisätty seurantaan!", ephemeral=True)

    @app_commands.command(name="twitch_poista", description="➖ Poista Twitch-kanava seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_poista(self, interaction: discord.Interaction, kayttaja: str):
        kayttaja = kayttaja.lower().strip()
        result = await self.bot.db.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": kayttaja})
        
        if result.deleted_count > 0:
            await interaction.response.send_message(f"🗑️ `{kayttaja}` poistettu seurannasta.", ephemeral=True)
        else:
            await interaction.response.send_message(f"❌ Kanavaa `{kayttaja}` ei löytynyt listalta.", ephemeral=True)

    @app_commands.command(name="twitch_lista", description="📜 Lista seurattavista Twitch-kanavista")
    async def twitch_lista(self, interaction: discord.Interaction):
        cursor = self.bot.db.twitch_col.find({"guild_id": interaction.guild.id})
        lista = await cursor.to_list(length=100)
        if not lista: 
            return await interaction.response.send_message("Palvelimella ei ole seurattavia kanavia.", ephemeral=True)
        
        txt = "\n".join([f"• {k['nimi']}" for k in lista])
        await interaction.response.send_message(f"**Seurattavat Twitch-kanavat:**\n{txt}", ephemeral=True)

    @check_twitch.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Twitch(bot))
