import discord
from discord import app_commands
from discord.ext import commands
import os
import sys
import aiohttp

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.twitch_id = os.environ.get("TWITCH_ID")
        self.twitch_secret = os.environ.get("TWITCH_SECRET")
        self.app_url = os.environ.get("APP_URL")

    @app_commands.command(name="ohje", description="📖 Näytä KAIKKI TeräsBotin komennot ja selitteet")
    async def ohje(self, interaction: discord.Interaction):
        """Tulostaa täysin kattavan ohjeen kaikista botin toiminnoista."""
        embed = discord.Embed(
            title="🤖 TeräsBot — Lopullinen Ohjekirja",
            description="Tässä on listattu jokainen botin 39 komennosta.",
            color=0x2d55ff
        )

        # Moderointi
        embed.add_field(
            name="🛡️ Moderointi",
            value=(
                "`/vankila` - Laita käyttäjä virtuaalivankilaan\n"
                "`/wanted` - Tee käyttäjästä etsintäkuulutus\n"
                "`/tyhjenna` - Poista viestejä kanavalta\n"
                "`/jaahy` - Laita käyttäjä jäähylle\n"
                "`/banni` - Anna porttikielto\n"
                "`/unban` - Poista banni ID:llä"
            ),
            inline=False
        )

        # Striimit
        embed.add_field(
            name="📺 Striimit (Twitch & Kick)",
            value=(
                "`/massatwitch` - Lisää rooli seurantaan\n"
                "`/twitch_lisaa` - Lisää striimaaja\n"
                "`/twitch_lista` - Näytä seurattavat\n"
                "`/twitch_tyhjennä` - Poista kaikki seurannat\n"
                "`/kick_lisaa` - Lisää Kick-kanava\n"
                "`/kick_lista` - Näytä Kick-seurannat"
            ),
            inline=False
        )

        # Viihde & Fun
        embed.add_field(
            name="🎲 Viihde & Fun",
            value=(
                "`/noppa` - Heitä noppaa\n"
                "`/kolikko` - Kruuna vai klaava\n"
                "`/kps` - Kivi, paperi, sakset\n"
                "`/rakkausmittari` - Mittaa rakkaus\n"
                "`/lause` - Generoi hauska lause\n"
                "`/läpsäise` - Läpsäise käyttäjää\n"
                "`/kasipallo` - Kysy taikapallolta"
            ),
            inline=False
        )

        # Työkalut & Yhteisö
        embed.add_field(
            name="⚙️ Järjestelmä & Yhteisö",
            value=(
                "`/synkkaa` - Päivitä komennot (Admin)\n"
                "`/restart` - Käynnistä uudelleen (Admin)\n"
                "`/tikettipaneeli` - Luo tikettisysteemi\n"
                "`/ehdota` - Jätä ehdotus palvelimelle\n"
                "`/tunnustus` - Lähetä anonyymi viesti\n"
                "`/kayttaja_info` - Näytä käyttäjän tiedot\n"
                "`/palvelin_info` - Näytä palvelimen tiedot\n"
                "`/kysely` - Luo uusi kysely"
            ),
            inline=False
        )

        # Musiikki
        embed.add_field(
            name="🎵 Musiikki",
            value=(
                "`/soita` - Toista musiikkia\n"
                "`/pysäytä` - Lopeta ja poistu\n"
                "`/ohita` - Hyppää seuraavaan kappaleeseen\n"
                "`/jono` - Näytä musiikkijono"
            ),
            inline=False
        )

        embed.set_footer(text="TeräsBot 2026 • Kaikki 39 komentoa listattu")
        await interaction.response.send_message(embed=embed)

    # ... pidetään loput massatwitch, synkkaa, restart jne. komennot samoina kuin aiemmin ...
    @app_commands.command(name="synkkaa", description="🔄 Päivitä botin komennot")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ {len(synced)} komentoa päivitetty!")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...")
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
