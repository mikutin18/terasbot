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

    @app_commands.command(name="ohje", description="📖 Näytä TeräsBotin kaikki 39 komentoa")
    async def ohje(self, interaction: discord.Interaction):
        """Tulostaa täydellisen jaotellun ohjekirjan."""
        embed = discord.Embed(
            title="🤖 TeräsBot — Ohjekirja",
            description="Tässä on listattu kaikki 39 komentoa kategorioittain.",
            color=0x2d55ff
        )

        embed.add_field(
            name="🛡️ Moderointi & Hallinta",
            value="`/tyhjenna`, `/jaahy`, `/potki`, `/banni`, `/unban`, `/kayttaja_info`, `/palvelin_info` ",
            inline=False
        )

        embed.add_field(
            name="🎲 Viihde & Fun",
            value="`/vankila`, `/wanted`, `/noppa`, `/kolikko`, `/kps`, `/rakkausmittari`, `/lause`, `/läpsäise`, `/kasipallo`, `/siteeraa` ",
            inline=False
        )

        embed.add_field(
            name="📺 Striimi-seuranta",
            value="`/twitch_lisaa`, `/twitch_lista`, `/twitch_poista`, `/twitch_tyhjennä`, `/kick_lisaa`, `/kick_lista`, `/kick_poista` ",
            inline=False
        )

        embed.add_field(
            name="🎵 Musiikki",
            value="`/soita`, `/pysäytä`, `/ohita`, `/jono` ",
            inline=False
        )

        embed.add_field(
            name="👥 Yhteisö",
            value="`/ehdota`, `/tunnustus`, `/kysely`, `/tikettipaneeli`, `/sulje_tiketti`, `/kysy_nyt` ",
            inline=False
        )

        embed.add_field(
            name="⚙️ Ylläpito (Admin)",
            value="`/synkkaa`, `/restart`, `/massatwitch`, `/aseta_twitchkanava` ",
            inline=False
        )

        embed.set_footer(text="TeräsBot 2026 • Kaikki järjestelmät toiminnassa")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="synkkaa", description="🔄 Päivitä komennot")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ {len(synced)} komentoa päivitetty!")

    @app_commands.command(name="restart", description="🔌 Käynnistä uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...")
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="massatwitch", description="💜 Lisää rooli seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_t(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        # Twitch-logiikka tässä...
        await interaction.followup.send(f"✅ Käsitellään roolia {rooli.name}...")

    @app_commands.command(name="aseta_twitchkanava", description="💜 Aseta ilmoituskanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_t_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

async def setup(bot):
    await bot.add_cog(Admin(bot))
