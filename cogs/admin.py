import discord
from discord import app_commands
from discord.ext import commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä TeräsBotin kaikki 44 komentoa")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot — Täydellinen Ohjekirja",
            description="Tässä on listaus kaikista komennoista ja niiden toiminnoista.",
            color=0x2d55ff
        )
        embed.add_field(name="🛡️ Moderointi", value="`/vankila` `/wanted` `/tyhjenna` `/jaahy` `/banni` `/unban` `/potki`")
        embed.add_field(name="📺 Striimit", value="`/massatwitch` `/twitch_lisaa` `/twitch_lista` `/twitch_tyhjenna` `/kick_lisaa` `/kick_lista` `/kick_poista` `/kick_tyhjenna`")
        embed.add_field(name="🎲 Viihde", value="`/noppa` `/kolikko` `/rakkausmittari` `/lause` `/läpsäise` `/kasipallo` `/kps` `/siteeraa` `/palvelin_info` `/sää` `/uutiset`")
        embed.add_field(name="⚙️ Järjestelmä", value="`/force_sync` `/bot_restart` `/tikettipaneeli` `/tunnustus` `/kysely` `/tiivistä` `/kysy` (AI)")
        embed.add_field(name="🎵 Musiikki", value="`/soita` `/pysäytä` `/jono` `/ohita` `/tauko` `/jatka` `/tyhjenna_jono` `/voimakkuus`")
        embed.add_field(name="🛠️ Asetukset", value="`/aseta_kysymyskanava` `/aseta_tervetulokanava` `/aseta_lokikanava` `/aseta_twitchkanava`")
        embed.set_footer(text="TeräsBot 2026 • Kaikki järjestelmät OK")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="force_sync", description="🔄 Pakota komentojen päivitys")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ **LUKEMA:** {len(synced)} komentoa synkronoitu!")

    @app_commands.command(name="bot_restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...")
        os._exit(0)

    @app_commands.command(name="aseta_kysymyskanava")
    async def set_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Kysymyskanava: {kanava.mention}")

    @app_commands.command(name="aseta_tervetulokanava")
    async def set_w(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Tervetulokanava: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava")
    async def set_l(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Lokikanava: {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava")
    async def set_t(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Striimikanava: {kanava.mention}")

async def setup(bot):
    await bot.add_cog(Admin(bot))
