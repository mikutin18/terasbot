import discord
from discord import app_commands
from discord.ext import commands
import os
import psutil
import time
from datetime import timedelta

class Owner(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # VAIHDA TÄMÄ OMAAN ID-NUMEROOSI (Varmista, että se on int)
        self.owner_id = 1467498145041744165 

    async def interaction_check(self, interaction: discord.Interaction):
        """Globaali tarkistus: Vain omistaja voi nähdä tai käyttää näitä komentoja."""
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("❌ Vain botin kehittäjällä on pääsy tähän.", ephemeral=True)
            return False
        return True

    @app_commands.command(name="broadcast", description="📢 Lähetä globaali tiedote kaikille palvelimille")
    async def broadcast(self, interaction: discord.Interaction, viesti: str):
        await interaction.response.defer(ephemeral=True)
        success = 0
        failed = 0

        for guild in self.bot.guilds:
            try:
                # Etsitään paras kanava ilmoitukselle
                conf = await self.bot.config_col.find_one({"guild_id": guild.id})
                target_id = None
                if conf:
                    target_id = conf.get("log_channel") or conf.get("twitch_announce_channel")
                
                channel = None
                if target_id:
                    channel = self.bot.get_channel(int(target_id))
                
                if not channel:
                    channel = guild.system_channel or next((c for c in guild.text_channels if c.permissions_for(guild.me).send_messages), None)

                if channel:
                    embed = discord.Embed(title="📢 TeräsBot Tiedote", description=viesti, color=0xff0000)
                    embed.set_footer(text=f"Lähettäjä: {interaction.user.display_name} • Globaali ilmoitus")
                    await channel.send(embed=embed)
                    success += 1
                else:
                    failed += 1
            except:
                failed += 1

        await interaction.followup.send(f"✅ Viesti lähetetty {success} palvelimelle. ❌ Epäonnistui {failed} palvelimella.")

    @app_commands.command(name="bot_stats", description="📊 Tarkista botin tekninen suorituskyky")
    async def stats(self, interaction: discord.Interaction):
        process = psutil.Process(os.getpid())
        mem = process.memory_info().rss / 1024 / 1024  # MB
        cpu = psutil.cpu_percent()
        ping = round(self.bot.latency * 1000)
        
        # Lasketaan uptime siististi
        uptime_seconds = int(time.time() - process.create_time())
        uptime_str = str(timedelta(seconds=uptime_seconds))

        embed = discord.Embed(title="📊 TeräsBot Järjestelmän tila", color=0x2ecc71)
        embed.add_field(name="🚀 Viive", value=f"**{ping}ms**", inline=True)
        embed.add_field(name="🧠 Muisti", value=f"**{mem:.1f} MB**", inline=True)
        embed.add_field(name="⚙️ Prosessori", value=f"**{cpu}%**", inline=True)
        embed.add_field(name="🌍 Palvelimet", value=f"**{len(self.bot.guilds)} kpl**", inline=True)
        embed.add_field(name="⏱️ Päälläoloaika", value=f"`{uptime_str}`", inline=False)
        embed.set_footer(text="Kehittäjän paneeli")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="blacklist_lisaa", description="🚫 Estä häiriköltä botin käyttö")
    async def blacklist_add(self, interaction: discord.Interaction, kayttaja_id: str):
        # Tallennetaan estolista suoraan MongoDB:hen
        await self.bot.db["blacklist"].update_one(
            {"user_id": str(kayttaja_id)}, 
            {"$set": {"blocked": True, "reason": "Developer action"}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Käyttäjä `{kayttaja_id}` on nyt estetty globaalisti.", ephemeral=True)

    @app_commands.command(name="leave_guild", description="🚪 Poistu palvelimelta (ID:llä)")
    async def leave_guild(self, interaction: discord.Interaction, palvelin_id: str):
        guild = self.bot.get_guild(int(palvelin_id))
        if guild:
            await guild.leave()
            await interaction.response.send_message(f"🚪 Poistuttu palvelimelta: **{guild.name}**", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Palvelinta ei löytynyt.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Owner(bot))
