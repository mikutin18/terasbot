import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä TeräsBotin kaikki 44 komentoa")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot — Täydellinen Ohjekirja",
            description="Tässä on listaus kaikista komennoista ja niiden toiminnoista.\nTeräsBot 2026 • Kaikki järjestelmät OK",
            color=0x2d55ff
        )

        embed.add_field(name="🛡️ Moderointi", value="`/vankila` `/wanted` `/tyhjenna` `/jaahy` `/banni` `/unban` `/potki`", inline=False)
        embed.add_field(name="📺 Striimit", value="`/massatwitch` `/twitch_lisaa` `/twitch_lista` `/twitch_tyhjenna` `/kick_lisaa` `/kick_lista` `/kick_poista` `/kick_tyhjenna`", inline=False)
        embed.add_field(name="🎲 Viihde", value="`/noppa` `/kolikko` `/rakkausmittari` `/lause` `/läpsäise` `/kasipallo` `/kps` `/siteeraa` `/palvelin_info` `/sää` `/uutiset`", inline=False)
        embed.add_field(name="⚙️ Hallinta", value="`/ohje` `/force_sync` `/bot_restart` `/tikettipaneeli` `/tunnustus` `/kysely` `/tiivistä` (AI)", inline=False)
        embed.add_field(name="🎵 Musiikki", value="`/soita` `/pysäytä` `/jono` `/ohita` `/tauko` `/jatka` `/tyhjenna_jono` `/voimakkuus`", inline=False)
        embed.add_field(name="🛠️ Asetukset", value="`/aseta_kysymyskanava` `/aseta_tervetulokanava` `/aseta_lokikanava` `/aseta_twitchkanava`", inline=False)

        embed.set_footer(text="Botti on aktiivinen ja kaikki 44 komentoa on rekisteröity!")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_kysymyskanava", description="🛠️ Aseta kanava kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_q_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"question_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Kysymyskanavaksi asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_tervetulokanava", description="🛠️ Aseta kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_w_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanavaksi asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava", description="🛠️ Aseta kanava boteille ja lokeille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_l_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"log_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Lokikanavaksi asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava", description="🛠️ Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_t_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimikanavaksi asetettu: {kanava.mention}")

    @app_commands.command(name="force_sync", description="🔄 Pakota komentojen päivitys")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync_all(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            self.bot.tree.clear_commands(guild=None)
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ **LUKEMA:** {len(synced)} komentoa synkronoitu!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

    @app_commands.command(name="bot_restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def reboot(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Restart...", ephemeral=True)
        os._exit(0)

async def setup(bot):
    # Poistetaan vanha lataus jos se on kummittelemassa
    if bot.get_cog("Admin"):
        await bot.remove_cog("Admin")
    await bot.add_cog(Admin(bot))
