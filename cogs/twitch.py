import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.twitch_check_loop.start()
        self.active_streams = {} # Välimuisti: {kanava_nimi: True/False}

    def cog_unload(self):
        self.twitch_check_loop.cancel()

    async def get_twitch_token(self):
        """Hakee OAuth-tokenin Twitch API:lle."""
        client_id = os.getenv("TWITCH_CLIENT_ID")
        client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        async with aiohttp.ClientSession() as session:
            url = f"https://id.twitch.tv/oauth2/token?client_id={client_id}&client_secret={client_secret}&grant_type=client_credentials"
            async with session.post(url) as resp:
                data = await resp.json()
                return data.get("access_token")

    @tasks.loop(minutes=2)
    async def twitch_check_loop(self):
        """Taustaprosessi, joka tarkistaa striimien tilat tietokannasta."""
        token = await self.get_twitch_token()
        client_id = os.getenv("TWITCH_CLIENT_ID")
        if not token or not client_id:
            return

        headers = {"Client-ID": client_id, "Authorization": f"Bearer {token}"}

        # Haetaan kaikki seurattavat kanavat MongoDB:stä
        cursor = self.bot.db["twitch_follows"].find({})
        async for entry in cursor:
            channel_name = entry["twitch_name"]
            guild_id = entry["guild_id"]

            async with aiohttp.ClientSession() as session:
                async with session.get(f"https://api.twitch.tv/helix/streams?user_login={channel_name}", headers=headers) as resp:
                    if resp.status != 200: continue
                    data = await resp.json()
                    
                    is_live = len(data.get("data", [])) > 0
                    stream_key = f"{guild_id}_{channel_name}"

                    if is_live:
                        if self.active_streams.get(stream_key) != "live":
                            self.active_streams[stream_key] = "live"
                            await self.send_twitch_announcement(guild_id, data["data"][0])
                    else:
                        self.active_streams[stream_key] = "offline"

    async def send_twitch_announcement(self, guild_id, stream_data):
        """Hakee kohdekanavan tietokannasta ja lähettää ilmoituksen."""
        # Haetaan palvelinkohtainen ilmoituskanava config-kokoelmasta
        config = await self.bot.config_col.find_one({"guild_id": guild_id})
        channel_id = config.get("twitch_announce_channel") if config else None
        
        if not channel_id: return
        
        target_channel = self.bot.get_channel(int(channel_id))
        if target_channel:
            embed = discord.Embed(
                title=f"🔴 {stream_data['user_name']} on NYT LIVENÄ!",
                url=f"https://twitch.tv/{stream_data['user_login']}",
                color=0x9146FF,
                description=f"**Peli:** {stream_data['game_name']}\n**Otsikko:** {stream_data['title']}"
            )
            # Muokataan thumbnail-URL oikeaan kokoon
            thumb = stream_data['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
            embed.set_image(url=thumb)
            
            await target_channel.send(content=f"🔔 Hei @everyone, **{stream_data['user_name']}** aloitti striimin!", embed=embed)

    @app_commands.command(name="twitch_lisaa", description="➕ Lisää Twitch-kanava seurantaan")
    async def add_twitch(self, interaction: discord.Interaction, twitch_nimi: str):
        """Tallentaa uuden seurattavan kanavan MongoDB:hen."""
        twitch_nimi = twitch_nimi.lower()
        
        # Tarkistetaan onko jo listalla
        exists = await self.bot.db["twitch_follows"].find_one({"guild_id": interaction.guild_id, "twitch_name": twitch_nimi})
        
        if exists:
            return await interaction.response.send_message(f"❌ {twitch_nimi} on jo seurantalistalla.", ephemeral=True)

        await self.bot.db["twitch_follows"].insert_one({
            "guild_id": interaction.guild_id,
            "twitch_name": twitch_nimi
        })
        
        await interaction.response.send_message(f"✅ Kanava **{twitch_nimi}** lisätty reaaliaikaiseen seurantaan!")

    @app_commands.command(name="twitch_tyhjenna", description="🗑️ Poista kaikki seurannat")
    async def clear_twitch(self, interaction: discord.Interaction):
        await self.bot.db["twitch_follows"].delete_many({"guild_id": interaction.guild_id})
        await interaction.response.send_message("🗑️ Kaikki Twitch-seurannat poistettu tältä palvelimelta.")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
