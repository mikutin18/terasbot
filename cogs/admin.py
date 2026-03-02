import discord
from discord.ext import commands
from discord import app_commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        """Palauttaa botin ohjekirjan kuvien mukailla tyylillä."""
        embed = discord.Embed(
            title="🤖 TeräsBot - Ohjekirja", 
            description="Tässä on listaus botin nykyisistä ominaisuuksista ja komennoista!\nKaikki komennot aloitetaan vinoviivalla `/` .",
            color=discord.Color.blue()
        )
        
        if self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)

        embed.add_field(name="🛡️ Moderointi (Ylläpito)", value=(
            "**/tyhjenna [määrä]** - Siivoa chatista viestejä\n"
            "**/jaahy [jäsen]** - Laita käyttäjä jäähylle\n"
            "**/potki [jäsen]** - Poista käyttäjä palvelimelta"
        ), inline=False)

        embed.add_field(name="⚙️ Asetukset (Admin)", value=(
            "**/aseta_tervetuloa** - Mihin tervetuloviestit menevät\n"
            "**/aseta_jasenrooli** - Rooli jonka Jäsen-nappi antaa\n"
            "**/synkkaa** - Päivitä komennot Discordiin 🔄"
        ), inline=False)

        embed.add_field(name="🎥 Striimi-ilmoitukset", value=(
            "**/twitch_lisaa** - Lisää Twitch-seuranta\n"
            "**/kick_lisaa** - Lisää Kick-seuranta\n"
            "**/twitch_lista** / **/kick_lista** - Näytä ketä seurataan"
        ), inline=False)

        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="synkkaa", description="🔄 Päivitä botin komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu {len(synced)} slash-komentoa!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
