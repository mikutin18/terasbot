import discord
from discord import app_commands
from discord.ext import commands
import os
import sys
import aiohttp

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Railwayn ympäristömuuttujat
        self.twitch_id = os.environ.get("TWITCH_ID")
        self.twitch_secret = os.environ.get("TWITCH_SECRET")
        self.app_url = os.environ.get("APP_URL")

    @app_commands.command(name="ohje", description="📖 Näytä kaikki TeräsBotin komennot ja selitteet")
    async def ohje(self, interaction: discord.Interaction):
        """Tulostaa kattavan ohjeen kaikista botin moduuleista selitteineen."""
        embed = discord.Embed(
            title="🤖 TeräsBot — Täydellinen Ohjekirja",
            description="Tässä on listaus kaikista komennoista ja niiden toiminnoista.",
            color=0x2d55ff
        )

        # Moderointi
        embed.add_field(
            name="🛡️ Moderointi",
            value=(
                "`/vankila` - Laita käyttäjä virtuaalivankilaan\n"
                "`/wanted` - Tee käyttäjästä etsintäkuulutus\n"
                "`/tyhjenna` - Poista viestejä kanavalta\n"
                "`/jaahy` - Laita käyttäjä jäähylle (timeout)\n"
                "`/banni` - Anna pysyvä porttikielto\n"
                "`/unban` - Poista banni ID:llä"
            ),
            inline=False
        )

        # Striimit
        embed.add_field(
            name="📺 Striimit (Twitch & Kick)",
            value=(
                "`/massatwitch` - Lisää koko rooli seurantaan\n"
                "`/twitch_lisaa` - Lisää yksittäinen kanava\n"
                "`/twitch_lista` - Näytä seurattavat kanavat\n"
                "`/twitch_tyhjennä` - Poista kaikki Twitch-seurannat\n"
                "`/kick_lista` - Näytä seurattavat Kick-kanavat"
            ),
            inline=False
        )

        # Viihde
        embed.add_field(
            name="🎲 Viihde & Fun",
            value=(
                "`/noppa` - Heitä noppaa (1-6)\n"
                "`/kolikko` - Kruuna vai klaava\n"
                "`/rakkausmittari` - Mittaa kahden käyttäjän välinen rakkaus\n"
                "`/lause` - Generoi satunnainen hauska lause\n"
                "`/läpsäise` - Läpsäise käyttäjää"
            ),
            inline=False
        )

        # Työkalut
        embed.add_field(
            name="⚙️ Järjestelmä & Hallinta",
            value=(
                "`/synkkaa` - Päivitä botin komennot (Admin)\n"
                "`/restart` - Käynnistä botti uudelleen (Admin)\n"
                "`/tikettipaneeli` - Luo uusi asiakaspalvelutiketti\n"
                "`/tunnustus` - Lähetä anonyymi viesti\n"
                "`/kysely` - Luo nopea kysely"
            ),
            inline=False
        )

        # Musiikki
        embed.add_field(
            name="🎵 Musiikki",
            value=(
                "`/soita` - Toista musiikkia hakusanalla tai linkillä\n"
                "`/pysäytä` - Lopeta musiikki ja poistu\n"
                "`/jono` - Näytä nykyinen musiikkijono"
            ),
            inline=False
        )

        embed.set_footer(text="TeräsBot 2026 • Kaikki järjestelmät OK")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="massatwitch", description="💜 Lisää roolin jäsenet reaaliaikaiseen seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_t(self, interaction: discord.Interaction, rooli: discord.Role):
        """Lisää roolin jäsenet Twitch-seurantaan."""
        await interaction.response.defer(ephemeral=True)
        auth_url = f"https://id.twitch.tv/oauth2/token?client_id={self.twitch_id}&client_secret={self.twitch_secret}&grant_type=client_credentials"
        async with aiohttp.ClientSession() as session:
            async with session.post(auth_url) as resp:
                token_data = await resp.json()
                token = token_data.get("access_token")
            if not token: return await interaction.followup.send("❌ Twitch-virhe!")
            headers = {"Client-ID": self.twitch_id, "Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            lisatyt, epäonnistuneet = 0, []
            for member in rooli.members:
                nimi = (member.nick or member.display_name).lower().replace(" ", "")
                async with session.get(f"https://api.twitch.tv/helix/users?login={nimi}", headers=headers) as r:
                    u_data = await r.json()
                    if not u_data.get('data'):
                        epäonnistuneet.append(member.display_name)
                        continue
                    user_id = u_data['data'][0]['id']
                await self.bot.db.twitch_users.update_one({"guild_id": interaction.guild.id, "twitch_name": nimi}, {"$set": {"user_id": user_id}}, upsert=True)
                sub_data = {"type": "stream.online", "version": "1", "condition": {"broadcaster_user_id": user_id}, "transport": {"method": "webhook", "callback": f"{self.app_url}/callback", "secret": "terasbot_webhook_secret_2026"}}
                await session.post("https://api.twitch.tv/helix/eventsub/subscriptions", headers=headers, json=sub_data)
                lisatyt += 1
        vastaus = f"✅ Lisätty **{lisatyt}** striimaajaa."
        if epäonnistuneet: vastaus += f"\n❌ Ei löytynyt: {', '.join(epäonnistuneet)}"
        await interaction.followup.send(vastaus)

    @app_commands.command(name="twitch_tyhjennä", description="🗑️ Tyhjennä koko palvelimen Twitch-lista")
    @app_commands.checks.has_permissions(administrator=True)
    async def clear_twitch(self, interaction: discord.Interaction):
        """Tyhjentää seurantalistan tietokannasta."""
        await interaction.response.defer(ephemeral=True)
        result = await self.bot.db.twitch_users.delete_many({"guild_id": interaction.guild.id})
        await interaction.followup.send(f"🗑️ Poistettu **{result.deleted_count}** kanavaa listalta.")

    @app_commands.command(name="aseta_twitchkanava", description="💜 Aseta ilmoituskanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_t_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        """Asettaa kanavan live-ilmoituksille."""
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Twitch-ilmoitukset ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="synkkaa", description="🔄 Päivitä botin komennot")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        """Pakottaa komentojen päivityksen."""
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ {len(synced)} komentoa päivitetty!")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        """Käynnistää botin uudelleen."""
        await interaction.response.send_message("🔄 Restarting...")
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
