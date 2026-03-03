import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import asyncio
import os

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_streams = {} # {guild_id: {kick_username, ...}}
        self.check_kick.start()

    def cog_unload(self):
        self.check_kick.cancel()

    async def hae_kick_tiedot(self, username):
        """Hakee kanavan tiedot Kickin sisäisestä API:sta."""
        url = f"https://kick.com/api/v1/channels/{username}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json"
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=10) as resp:
                    if resp.status == 200:
                        return await resp.json()
                    return None
        except Exception as e:
            return None

    @tasks.loop(minutes=3) # Kick on tarkempi rate-limiteistä, 3min on turvallisempi
    async def check_kick(self):
        # Haetaan asetukset config-kokoelmasta
        cursor = self.bot.config_col.find({"kick_channel_id": {"$exists": True}})
        guilds = await cursor.to_list(length=1000)

        for g_data in guilds:
            guild_id = g_data["guild_id"]
            channel_id = g_data["kick_channel_id"]
            
            s_cursor = self.bot.db.kick_col.find({"guild_id": guild_id})
            seurattavat = await s_cursor.to_list(length=100)
            
            if not seurattavat: continue
            
            current_live_names = set()
            for s in seurattavat:
                username = s['nimi']
                data = await self.hae_kick_tiedot(username)
                
                # Pieni viive hakuun API:n kuormituksen välttämiseksi
                await asyncio.sleep(1)

                if data and data.get("livestream"):
                    current_live_names.add(username)
                    
                    if guild_id not in self.active_streams:
                        self.active_streams[guild_id] = set()

                    if username not in self.active_streams[guild_id]:
                        await self.laheta_ilmoitus(data, channel_id)
                        self.active_streams[guild_id].add(username)

            if guild_id in self.active_streams:
                self.active_streams[guild_id] = {name for name in self.active_streams[guild_id] if name in current_live_names}

    async def laheta_ilmoitus(self, data, channel_id):
        kanava = self.bot.get_channel(int(channel_id))
        if not kanava: return

        user = data.get("user", {})
        stream = data.get("livestream", {})
        username = user.get('username', 'Unknown')
        
        embed = discord.Embed(
            title=f"💚 {username} on nyt LIVE (Kick)!",
            description=f"**{stream.get('session_title', 'Ei otsikkoa')}**\n\nKategoria: {stream.get('categories', [{}])[0].get('name', 'Muu')}",
            url=f"https://kick.com/{username}",
            color=0x53FC18
        )
        
        if stream.get('thumbnail'):
            embed.set_image(url=stream['thumbnail'].get('url'))
        
        if user.get('avatar'):
            embed.set_thumbnail(url=user['avatar'])

        await kanava.send(content=f"🟢 **{username}** aloitti striimin Kickissä! @everyone", embed=embed)

    # --- SLASH KOMENNOT ---

    @app_commands.command(name="kick_lisaa", description="➕ Lisää Kick-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def kick_lisaa(self, interaction: discord.Interaction, kayttaja: str):
        kayttaja = kayttaja.lower().strip()
        await self.bot.db.kick_col.update_one(
            {"guild_id": interaction.guild.id, "nimi": kayttaja},
            {"$set": {"nimi": kayttaja}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kick-kanava `{kayttaja}` lisätty seurantaan!", ephemeral=True)

    @app_commands.command(name="kick_poista", description="➖ Poista Kick-kanava seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def kick_poista(self, interaction: discord.Interaction, kayttaja: str):
        kayttaja = kayttaja.lower().strip()
        result = await self.bot.db.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": kayttaja})
        
        if result.deleted_count > 0:
            await interaction.response.send_message(f"🗑️ `{kayttaja}` poistettu Kick-seurannasta.", ephemeral=True)
        else:
            await interaction.response.send_message(f"❌ Kanavaa `{kayttaja}` ei löytynyt listalta.", ephemeral=True)

    @app_commands.command(name="kick_lista", description="📜 Lista seurattavista Kick-kanavista")
    async def kick_lista(self, interaction: discord.Interaction):
        cursor = self.bot.db.kick_col.find({"guild_id": interaction.guild.id})
        lista = await cursor.to_list(length=100)
        if not lista: 
            return await interaction.response.send_message("Ei seurattavia Kick-kanavia.", ephemeral=True)
        
        txt = "\n".join([f"• {k['nimi']}" for k in lista])
        await interaction.response.send_message(f"**Seurattavat Kick-kanavat:**\n{txt}", ephemeral=True)

    @check_kick.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Kick(bot))
