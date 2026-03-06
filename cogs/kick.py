import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
import json

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.kick_check_loop.start()
        self.active_streams = {} # Välimuisti {guild_user: status}

    def cog_unload(self):
        self.kick_check_loop.cancel()

    @tasks.loop(minutes=2)
    async def kick_check_loop(self):
        """Tarkistaa Kick-striimaajat tietokannasta."""
        cursor = self.bot.db["kick_follows"].find({})
        
        async with aiohttp.ClientSession() as session:
            async for entry in cursor:
                channel_name = entry["kick_name"]
                guild_id = entry["guild_id"]
                
                # Kick API (epävirallinen mutta toimiva reitti)
                url = f"https://kick.com/api/v1/channels/{channel_name}"
                headers = {"User-Agent": "Mozilla/5.0"} # Kick vaatii User-Agentin
                
                try:
                    async with session.get(url, headers=headers) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            is_live = data.get("livestream") is not None
                            
                            stream_key = f"{guild_id}_{channel_name}"
                            
                            if is_live:
                                if self.active_streams.get(stream_key) != "live":
                                    self.active_streams[stream_key] = "live"
                                    await self.send_kick_announcement(guild_id, data)
                            else:
                                self.active_streams[stream_key] = "offline"
                except Exception as e:
                    print(f"Kick-virhe ({channel_name}): {e}")

    async def send_kick_announcement(self, guild_id, data):
        """Hakee kanavan tietokannasta ja lähettää Kick-ilmoituksen."""
        config = await self.bot.config_col.find_one({"guild_id": guild_id})
        # Käytetään samaa tai omaa kanavaa kuin Twitchille
        channel_id = config.get("twitch_announce_channel") if config else None
        
        if not channel_id: return
        
        target_channel = self.bot.get_channel(int(channel_id))
        if target_channel:
            stream = data["livestream"]
            embed = discord.Embed(
                title=f"💚 {data['user']['username']} on LIVENÄ KICKISSÄ!",
                url=f"https://kick.com/{data['slug']}",
                color=0x53FC18, # Kickin vihreä
                description=f"**Kategoria:** {stream['categories'][0]['name'] if stream['categories'] else 'Yleinen'}\n**Otsikko:** {stream['session_title']}"
            )
            if stream.get("thumbnail"):
                embed.set_image(url=stream["thumbnail"]["url"])
            
            await target_channel.send(content=f"🔔 Hei @everyone, **{data['user']['username']}** on livenä Kickissä!", embed=embed)

    @app_commands.command(name="kick_lisaa", description="➕ Lisää Kick-kanava seurantaan")
    async def add_kick(self, interaction: discord.Interaction, kick_nimi: str):
        kick_nimi = kick_nimi.lower()
        exists = await self.bot.db["kick_follows"].find_one({"guild_id": interaction.guild_id, "kick_name": kick_nimi})
        
        if exists:
            return await interaction.response.send_message(f"❌ {kick_nimi} on jo listalla.", ephemeral=True)

        await self.bot.db["kick_follows"].insert_one({
            "guild_id": interaction.guild_id,
            "kick_name": kick_nimi
        })
        await interaction.response.send_message(f"✅ Kick-kanava **{kick_nimi}** lisätty seurantaan!")

    @app_commands.command(name="kick_tyhjenna", description="🗑️ Tyhjennä Kick-seurannat")
    async def clear_kick(self, interaction: discord.Interaction):
        await self.bot.db["kick_follows"].delete_many({"guild_id": interaction.guild_id})
        await interaction.response.send_message("🗑️ Kaikki Kick-seurannat poistettu.")

async def setup(bot):
    await bot.add_cog(Kick(bot))
