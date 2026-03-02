import discord
from discord.ext import commands
from discord import app_commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin virallinen ohjekirja")
    async def ohje(self, interaction: discord.Interaction):
        """Luo ohjekirjan, joka listaa kaikki botin ominaisuudet."""
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja", 
            description="Tässä on kattava listaus kaikista komennoista.\nKaikki komennot alkavat vinoviivalla `/`.",
            color=0x2d55ff
        )
        
        if self.bot.user and self.bot.user.display_avatar:
            embed.set_author(name="TeräsBot", icon_url=self.bot.user.display_avatar.url)
            embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        # 🛡️ Moderointi & Tila
        embed.add_field(name="🛡️ Moderointi & Tila", value=(
            "`/tyhjenna [määrä]` - Poista viestejä kanavalta\n"
            "`/jaahy [jäsen] [aika]` - Laita käyttäjä aikalisälle\n"
            "`/potki [jäsen]` - Poista käyttäjä palvelimelta\n"
            "`/tila` - Tarkista botin tekninen kunto 📊"
        ), inline=False)

        # 🎥 Striimi-ilmoitukset
        embed.add_field(name="🎥 Striimi-ilmoitukset (Twitch & Kick)", value=(
            "`/twitch_lisaa [nimi]` - Lisää Twitch-kanava\n"
            "`/kick_lisaa [nimi]` - Lisää Kick-kanava\n"
            "`/twitch_lista` / `/kick_lista` - Näytä seurattavat\n"
            "`/poista [nimi]` - Lopeta seuranta\n"
            "`/nollaa` - Tyhjennä kaikki seurannat"
        ), inline=False)

        # 🛠️ Yhteisö & Viihde
        embed.add_field(name="🛠️ Yhteisö & Viihde", value=(
            "`/kysely [kysymys]` - Luo äänestys 📊\n"
            "`/vankila [@kaveri]` - Heitä joku tyrmään! 🚔\n"
            "`/wanted [@kaveri]` - Tee etsintäkuulutus! 🤠\n"
            "`/ehdota [asia]` - Lähetä parannusehdotus 💡\n"
            "`/tikettipaneeli` - Avaa tuki-paneeli 🎫"
        ), inline=False)

        # ⚙️ Admin-asetukset
        embed.add_field(name="⚙️ Admin-asetukset", value=(
            "`/aseta_tervetuloa [kanava]` - Tervetulokanava\n"
            "`/aseta_jasenrooli [rooli]` - Jäsen-nappi\n"
            "`/aseta_striimaajarooli [rooli]` - Striimaaja-nappi\n"
            "`/restart` - Käynnistä botti uudelleen 🔌"
        ), inline=False)

        embed.set_footer(text="TeräsBot • Pysyy pystyssä koodilla ja kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # --- ADMIN TOIMINNALLISUUDET ---

    @app_commands.command(name="aseta_tervetuloa", description="👋 Valitse kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"welcome_channel_id": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetuloviestit ohjattu kanavalle: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_jasenrooli", description="✨ Valitse rooli jonka Jäsen-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"member_role_id": str(rooli.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**", ephemeral=True)

    @app_commands.command(name="aseta_striimaajarooli", description="🎭 Valitse rooli jonka Striimaaja-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"streamer_role_id": str(rooli.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**", ephemeral=True)

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        if hasattr(self.bot, 'db_client'):
            self.bot.db_client.close()
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
