import discord

from discord import app_commands

from discord.ext import commands

import traceback

import sys


class Admin(commands.Cog):

    def __init__(self, bot):

        self.bot = bot

        # Rekisteröidään virheen käsittelijä, kun moduuli ladataan

        self.bot.tree.on_error = self.on_app_command_error


    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):

        """Tämä funktio ajetaan AINA, kun slash-komento epäonnistuu."""

        

        # 1. Selvitetään virheen tyyppi

        if isinstance(error, app_commands.MissingPermissions):

            return await interaction.response.send_message(f"🚫 Sinulla ei ole oikeuksia käyttää tätä! (Tarvitset: {', '.join(error.missing_permissions)})", ephemeral=True)

        

        if isinstance(error, app_commands.CommandOnCooldown):

            return await interaction.response.send_message(f"⏳ Rauhoitu! Voit käyttää tätä uudelleen {error.retry_after:.1f}s kuluttua.", ephemeral=True)


        # 2. Jos kyseessä on oikea koodivirhe (Bug), lähetetään lokit ylläpitäjälle

        # Haetaan virheen koko polku (traceback)

        error_type, error_value, error_traceback = sys.exc_info()

        full_error = "".join(traceback.format_exception(error_type, error_value, error_traceback))


        # Tulostetaan myös Railwayn lokeihin

        print(f"❌ VIRHE KOMENNOSSA {interaction.command.name}:\n{full_error}")


        # 3. Yritetään lähettää ilmoitus ylläpitokanavalle

        # HUOM: Vaihda tähän oma kanava-ID:si tai käytä tietokanta-asetusta

        log_channel_id = 1481420677893591221  # <--- LAITA TÄHÄN OMA KANAVA-ID

        log_channel = self.bot.get_channel(log_channel_id)


        embed = discord.Embed(

            title="⚠️ Koodivirhe havaittu!",

            color=discord.Color.red(),

            timestamp=discord.utils.utcnow()

        )

        embed.add_field(name="Komento", value=f"`/{interaction.command.name}`", inline=True)

        embed.add_field(name="Käyttäjä", value=f"{interaction.user} ({interaction.user.id})", inline=True)

        

        # Leikataan virheviesti, jos se on yli 1024 merkkiä (Discordin raja)

        short_error = (full_error[:1021] + "...") if len(full_error) > 1024 else full_error

        embed.add_field(name="Virheviesti", value=f"```py\n{short_error}\n```", inline=False)


        if log_channel:

            await log_channel.send(embed=embed)

        

        # 4. Vastataan käyttäjälle jotain kohteliasta

        try:

            msg = "Sori! Tapahtui odottamaton virhe. Kehittäjälle on ilmoitettu. 🛠️"

            if interaction.response.is_done():

                await interaction.followup.send(msg, ephemeral=True)

            else:

                await interaction.response.send_message(msg, ephemeral=True)

        except:

            pass


    @app_commands.command(name="testi_virhe", description="⚙️ Kehittäjille: Testaa virhevahtia")

    @app_commands.checks.has_permissions(administrator=True)

    async def test_error(self, interaction: discord.Interaction):

        """Tämä komento kaatuu tahallaan testausta varten."""

        await interaction.response.send_message("Laukaistaan virhe...")

        # Tahallinen nollalla jakaminen

        1 / 0


async def setup(bot):

    await bot.add_cog(Admin(bot))
