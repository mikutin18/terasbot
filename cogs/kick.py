import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.kick_check_loop.start()
        self.active = {}

    def cog_unload(self): self.kick_check_loop.cancel()

    @tasks.loop(minutes=2)
    async def kick_check_loop(self):
        cursor = self.bot.db["kick_follows"].find({})
        async with aiohttp.ClientSession() as s:
            async for entry in cursor:
                name, g_id = entry["kick_name"], entry["guild_id"]
                async with s.get(f"https://kick.com/api/v1/channels/{name}", headers={"User-Agent":"Mozilla/5.0"}) as r:
                    if r.status == 200:
                        data = await r.json()
                        live = data.get("livestream") is not None
                        key = f"{g_id}_{name}"
                        if live and self.active.get(key) != "live":
                            self.active[key] = "live"
                            await self.announce(g_id, data)
                        elif not live: self.active[key] = "offline"

    async def announce(self, g_id, d):
        conf = await self.bot.config_col.find_one({"guild_id": g_id})
        ch_id = conf.get("twitch_announce_channel") if conf else None
        ch = self.bot.get_channel(int(ch_id)) if ch_id else None
        if ch:
            e = discord.Embed(title=f"💚 {d['user']['username']} on livenä Kickissä!", url=f"https://kick.com/{d['slug']}", color=0x53FC18)
            await ch.send(embed=e)

    @app_commands.command(name="kick_lisaa")
    async def add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["kick_follows"].insert_one({"guild_id": interaction.guild_id, "kick_name": nimi.lower()})
        await interaction.response.send_message(f"✅ Kick lisätty: {nimi}")

    @app_commands.command(name="kick_lista")
    async def list(self, interaction: discord.Interaction): await interaction.response.send_message("📜 Kick-lista (DB)")

    @app_commands.command(name="kick_poista")
    async def remove(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["kick_follows"].delete_one({"guild_id": interaction.guild_id, "kick_name": nimi.lower()})
        await interaction.response.send_message(f"🗑️ Poistettu: {nimi}")

    @app_commands.command(name="kick_tyhjenna")
    async def clear(self, interaction: discord.Interaction):
        await self.bot.db["kick_follows"].delete_many({"guild_id": interaction.guild_id})
        await interaction.response.send_message("🗑️ Kick-lista tyhjennetty.")

async def setup(bot): await bot.add_cog(Kick(bot))
