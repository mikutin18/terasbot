import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista 40 komennosta")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot - Kaikki Komennot", color=0x2d55ff)
        
        # Päivitetty kategoriat vastaamaan 40 komentoa
        embed.add_field(name="🛡️ Moderointi (6)", value="`vankila`, `wanted`, `tyhjenna`, `jaahy`, `banni`, `unban` ", inline=False)
        embed.add_field(name="📺 Striimit (5)", value="`massatwitch`, `twitch_lisaa`, `twitch_lista`, `twitch_tyhjenna`, `kick_lista` ", inline=False)
        embed.add_field(name="🎲 Viihde & Fun (11)", value="`noppa`, `kolikko`, `rakkausmittari`, `lause`, `läpsäise`, `kasipallo`, `kps`, `siteeraa` jne.", inline=False)
        embed.add_field(name="⚙️ Järjestelmä & Hallinta (6)", value="`synkkaa`, `restart`, `tikettipaneeli`, `tunnustus`, `kysely`, `aseta_lokikanava` ", inline=False)
        embed.add_field(name="🎵 Musiikki (4)", value="`soita`, `pysäytä`, `jono`, `ohita` ", inline=False)
        embed.add_field(name="🦵 Kick (3)", value="`kick_lisaa`, `kick_lista`, `kick_poista` ", inline=False)
        embed.add_field(name="📊 Yhteisö (5)", value="`ehdota`, `kysy_nyt`, `tunnustus`, `kysely`, `sulje_tiketti` ", inline=False)
        
        embed.set_footer(text="TeräsBot 2026 • Kaikki järjestelmät OK • 40 komentoa aktiivisena")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="synkkaa", description="🔄 Päivitä botin komennot (Admin)")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync_commands(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ **{len(synced)} komentoa päivitetty!**")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...")
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="aseta_twitchkanava", description="📺 Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_twitch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"twitch_channel_id": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Twitch-ilmoitukset ohjattu kanavalle {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava", description="📝 Aseta kanava lokeille ja tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_logs(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"log_channel_id": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lokit ja ilmoitukset ohjattu kanavalle {kanava.mention}")

    @app_commands.command(name="massatwitch", description="💜 Lisää rooli seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_twitch(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.send_message(f"⌛ Aloitetaan roolin {rooli.name} käsittely...")

async def setup(bot):
    await bot.add_cog(Admin(bot))
