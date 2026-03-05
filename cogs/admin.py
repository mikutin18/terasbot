import discord
from discord import app_commands
from discord.ext import commands
import os
import sys

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista 39 komennosta")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot - Kaikki Komennot", color=0x2d55ff)
        embed.description = (
            "**Viihde (11):** vankila, wanted, palvelin_info, kasipallo, rakkausmittari, kolikko, noppa, kps, siteeraa, lause, läpsäise\n"
            "**Moderointi (6):** tyhjenna, jaahy, potki, banni, unban, kayttaja_info\n"
            "**Yhteisö (6):** ehdota, kysy_nyt, tunnustus, kysely, tikettipaneeli, sulje_tiketti\n"
            "**Twitch (4):** twitch_lisaa, twitch_lista, twitch_poista, twitch_tyhjenna\n"
            "**Musiikki (4):** soita, ohita, jono, pysäytä\n"
            "**Kick (3):** kick_lisaa, kick_lista, kick_poista\n"
            "**Ylläpito (5):** ohje, synkkaa, restart, massatwitch, aseta_twitchkanava"
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="synkkaa", description="🔄 Pakota kaikkien 39 komennon päivitys")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronointi onnistui! {len(synced)} komentoa päivitetty.")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe synkronoinnissa: {e}")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen (Vain Admin)")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään bottia uudelleen... Hetki pieni.")
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="massatwitch", description="💜 Lisää kaikki tietyn roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_twitch(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.send_message(f"⌛ Aloitetaan roolin **{rooli.name}** jäsenten haku. Tämä voi kestää...")

    @app_commands.command(name="aseta_twitchkanava", description="📺 Valitse kanava, jonne Twitch-ilmoitukset tulevat")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_twitch_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"twitch_channel_id": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Twitch-ilmoitukset lähetetään jatkossa kanavalle {kanava.mention}")

async def setup(bot):
    await bot.add_cog(Admin(bot))
