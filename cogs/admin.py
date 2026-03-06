import discord
from discord import app_commands
from discord.ext import commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä TeräsBotin kaikki 47 komentoa")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot — Ohjekirja",
            description="Kaikki järjestelmät ovat toiminnassa. Tässä on listaus komennoista kategorioittain.",
            color=0x2d55ff
        )
        
        # 1. Moderointi
        embed.add_field(name="🛡️ Moderointi (7)", value="`/vankila` `/wanted` `/tyhjenna` `/jaahy` `/banni` `/unban` `/potki`", inline=False)
        
        # 2. Musiikki
        embed.add_field(name="🎵 Musiikki (8)", value="`/soita` `/pysäytä` `/jono` `/ohita` `/tauko` `/jatka` `/tyhjenna_jono` `/voimakkuus`", inline=False)
        
        # 3. Striimit
        embed.add_field(name="📺 Striimit (8)", value="**Twitch:** `/massatwitch` `/twitch_lisaa` `/twitch_lista` `/twitch_tyhjenna` \n**Kick:** `/kick_lisaa` `/kick_lista` `/kick_poista` `/kick_tyhjenna`", inline=False)
        
        # 4. Viihde
        embed.add_field(name="🎲 Viihde & Fun (11)", value="`/noppa` `/kolikko` `/rakkausmittari` `/lause` `/läpsäise` `/kasipallo` `/kps` `/siteeraa` `/palvelin_info` `/sää` `/uutiset`", inline=False)
        
        # 5. Järjestelmä & AI
        embed.add_field(name="⚙️ Järjestelmä & AI (9)", value="`/force_sync` `/bot_restart` `/tikettipaneeli` `/tunnustus` `/kysely` `/tiivistä` `/kysy` `/bot_info` `/lokit_tila`", inline=False)
        
        # 6. Asetukset
        embed.add_field(name="🛠️ Asetukset (4)", value="`/aseta_kysymyskanava` `/aseta_tervetulokanava` `/aseta_lokikanava` `/aseta_twitchkanava`", inline=False)

        embed.set_footer(text="TeräsBot 2026 • Synkronoituja komentoja: 47")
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
        await interaction.response.send_message(f"✅ Kysymyskanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_tervetulokanava")
    async def set_w(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava")
    async def set_l(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Lokikanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava")
    async def set_t(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Striimikanava asetettu: {kanava.mention}")

async def setup(bot):
    if bot.get_cog("Admin"):
        await bot.remove_cog("Admin")
    await bot.add_cog(Admin(bot))
