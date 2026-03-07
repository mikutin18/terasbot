import discord
from discord import app_commands
from discord.ext import commands
import os
import psutil
import time

class Owner(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # VAIHDA TÄMÄ OMAAN ID-NUMEROOSI
        self.owner_id = 1467498145041744165 

    async def cog_check(self, ctx):
        """Varmistaa, että vain omistaja voi käyttää tämän moduulin komentoja."""
        return ctx.author.id == self.owner_id

    @app_commands.command(name="broadcast", description="📢 Lähetä viesti kaikille palvelimille")
    @app_commands.default_permissions(administrator=True)
    async def broadcast(self, interaction: discord.Interaction, viesti: str):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Pääsy evätty.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True)
        success = 0
        failed = 0

        for guild in self.bot.guilds:
            # Etsitään sopiva kanava (log-, twitch- tai järjestelmäkanava)
            conf = await self.bot.config_col.find_one({"guild_id": guild.id})
            target_id = conf.get("log_channel") or conf.get("twitch_announce_channel") or guild.system_channel.id if guild.system_channel else None
            
            if target_id:
                channel = self.bot.get_channel(int(target_id))
                if channel:
                    try:
                        embed = discord.Embed(title="📢 TeräsBot Tiedote", description=viesti, color=0xff0000)
                        embed.set_footer(text="Tämä on globaali viesti botin kehittäjältä.")
                        await channel.send(embed=embed)
                        success += 1
                        continue
                    except: pass
            failed += 1

        await interaction.followup.send(f"✅ Viesti lähetetty {success} palvelimelle. ❌ Epäonnistui {failed} palvelimella.")

    @app_commands.command(name="bot_stats", description="📊 Tarkista botin suorituskyky")
    async def stats(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌", ephemeral=True)

        process = psutil.Process(os.getpid())
        mem = process.memory_info().rss / 1024 / 1024  # MB
        cpu = psutil.cpu_percent()
        ping = round(self.bot.latency * 1000)
        uptime = time.time() - process.create_time()

        embed = discord.Embed(title="📊 TeräsBot Tilastot", color=0x2ecc71)
        embed.add_field(name="Viive (Ping)", value=f"{ping}ms")
        embed.add_field(name="Muisti (RAM)", value=f"{mem:.2f} MB")
        embed.add_field(name="Suoritin (CPU)", value=f"{cpu}%")
        embed.add_field(name="Palvelimet", value=str(len(self.bot.guilds)))
        embed.set_footer(text=f"Uptime: {int(uptime // 3600)}h {int((uptime % 3600) // 60)}m")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="blacklist_lisaa", description="🚫 Estä käyttäjää käyttämästä bottia")
    async def blacklist_add(self, interaction: discord.Interaction, kayttaja_id: str):
        if interaction.user.id != self.owner_id: return
        await self.bot.db["blacklist"].update_one({"user_id": kayttaja_id}, {"$set": {"blocked": True}}, upsert=True)
        await interaction.response.send_message(f"🚫 Käyttäjä `{kayttaja_id}` on nyt estolistalla.", ephemeral=True)

    @app_commands.command(name="leave_guild", description="🚪 Poistu palvelimelta etänä")
    async def leave_guild(self, interaction: discord.Interaction, palvelin_id: str):
        if interaction.user.id != self.owner_id: return
        guild = self.bot.get_guild(int(palvelin_id))
        if guild:
            await guild.leave()
            await interaction.response.send_message(f"✅ Poistuttu palvelimelta: {guild.name}", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Palvelinta ei löytynyt.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Owner(bot))