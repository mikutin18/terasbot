import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.twitch_check_loop.start()
        self.active_streams = {}

    def cog_unload(self): self.twitch_check_loop.cancel()

    async def get_token(self):
        c_id, c_sec = os.getenv("TWITCH_CLIENT_ID"), os.getenv("TWITCH_CLIENT_SECRET")
        async with aiohttp.ClientSession() as s:
            async with s.post(f"https://id.twitch.tv/oauth2/token?client_id={c_id}&client_secret={c_sec}&grant_type=client_credentials") as r:
                return (await r.json()).get("access_token")

    @tasks.loop(minutes=2)
    async def twitch_check_loop(self):
        token = await self.get_token()
        headers = {"Client-ID": os.getenv("TWITCH_CLIENT_ID"), "Authorization": f"Bearer {token}"}
        cursor = self.bot.db["twitch_follows"].find({})
        async for entry in cursor:
            name, g_id = entry["twitch_name"], entry["guild_id"]
            async with aiohttp.ClientSession() as s:
                async with s.get(f"https://api.twitch.tv/helix/streams?user_login={name}", headers=headers) as r:
                    data = await r.json()
                    is_live = len(data.get("data", [])) > 0
                    key = f"{g_id}_{name}"
                    if is_live and self.active_streams.get(key) != "live":
                        self.active_streams[key] = "live"
                        await self.announce(g_id, data["data"][0])
                    elif not is_live: self.active_streams[key] = "offline"

    async def announce(self, g_id, d):
        conf = await self.bot.config_col.find_one({"guild_id": g_id})
        ch_id = conf.get("twitch_announce_channel") if conf else None
        ch = self.bot.get_channel(int(ch_id)) if ch_id else None
        if ch:
            e = discord.Embed(title=f"🔴 {d['user_name']} on livenä!", url=f"https://twitch.tv/{d['user_login']}", color=0x9146FF)
            e.set_image(url=d['thumbnail_url'].replace("{width}","1280").replace("{height}","720"))
            await ch.send(content="@everyone", embed=e)

    @app_commands.command(name="twitch_lisaa")
    async def add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["twitch_follows"].insert_one({"guild_id": interaction.guild_id, "twitch_name": nimi.lower()})
        await interaction.response.send_message(f"✅ Lisätty: {nimi}")

    @app_commands.command(name="twitch_lista")
    async def list(self, interaction: discord.Interaction): await interaction.response.send_message("📜 Seurantalista (DB)")

    @app_commands.command(name="twitch_tyhjenna")
    async def clear(self, interaction: discord.Interaction):
        await self.bot.db["twitch_follows"].delete_many({"guild_id": interaction.guild_id})
        await interaction.response.send_message("🗑️ Tyhjennetty.")

async def setup(bot): await bot.add_cog(Twitch(bot))
