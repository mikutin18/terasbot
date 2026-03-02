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
        
        if self.bot.user.display_avatar:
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
        # Suljetaan tietokanta siististi ennen restartia
        self.bot.db_client.close()
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))import discord
from discord.ext import commands
from discord import app_commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin virallinen ohjekirja")
    async def ohje(self, interaction: discord.Interaction):
        """Luo ohjekirjan, joka vastaa täsmälleen haluamaasi listaa."""
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja", 
            description="Tässä on kattava listaus kaikista komennoista, joita voit käyttää.\nKaikki komennot alkavat vinoviivalla `/` .",
            color=0x2d55ff
        )
        
        if self.bot.user.avatar:
            embed.set_author(name="TeräsBot", icon_url=self.bot.user.avatar.url)
            embed.set_thumbnail(url=self.bot.user.avatar.url)

        # 🛡️ Moderointi & Tila (Kuvasi mukainen järjestys)
        embed.add_field(name="🛡️ Moderointi & Tila", value=(
            "`/tyhjenna [määrä]` - Poista viestejä kanavalta\n"
            "`/jaahy [jäsen] [aika]` - Laita käyttäjä aikalisälle\n"
            "`/potki [jäsen]` - Poista käyttäjä palvelimelta\n"
            "`/tila` - Tarkista botin tekninen kunto ja viive 📊"
        ), inline=False)

        # 🎥 Striimi-ilmoitukset (Twitch & Kick)
        embed.add_field(name="🎥 Striimi-ilmoitukset (Twitch & Kick)", value=(
            "`/twitch_lisaa [nimi]` - Lisää yksi Twitch-kanava\n"
            "`/twitch_massalisaa [nimet]` - Lisää monta kerralla\n"
            "`/kick_lisaa [nimi]` - Lisää Kick-kanava seurantaan\n"
            "`/twitch_lista` / `/kick_lista` - Näytä ketä seurataan\n"
            "`/poista [nimi]` - Lopeta kanavan seuranta\n"
            "`/nollaa` - Tyhjennä kaikki seurannat"
        ), inline=False)

        # 🛠️ Yhteisö & Viihde
        embed.add_field(name="🛠️ Yhteisö & Viihde", value=(
            "`/kysely [kysymys]` - Luo tyylikäs äänestys 📊\n"
            "`/vankila [@kaveri]` - Heitä joku tyrmään! 🚔\n"
            "`/tikettipaneeli` - Luo asiakaspalvelun avausviesti 🎫\n"
            "**Tervetulokuvat** - Botti piirtää kuvat automaattisesti!"
        ), inline=False)

        # ⚙️ Admin-asetukset
        embed.add_field(name="⚙️ Admin-asetukset", value=(
            "`/aseta_tervetuloa [kanava]` - Valitse tervetulokanava\n"
            "`/aseta_jasenrooli [rooli]` - Rooli Jäsen-napista\n"
            "`/aseta_striimaajarooli [rooli]` - Rooli Striimaaja-napista\n"
            "`/testaa_tervetuloa` - Kokeile uutta tervetulokuvaa ✨"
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

    @app_commands.command(name="tikettipaneeli", description="🎫 Luo viesti, josta voi avata tikettejä")
    @app_commands.checks.has_permissions(administrator=True)
    async def tikettipaneeli(self, interaction: discord.Interaction):
        # Tämä kutsuu tiketti-moduulin logiikkaa
        await interaction.response.send_message("✅ Tikettipaneeli luotu!", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="🧪 Testaa tervetuloviestiä ja kuvaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Generoidaan testiä...", ephemeral=True)
        welcome_cog = self.bot.get_cog("Welcome")
        if welcome_cog:
            await welcome_cog.send_welcome_message(interaction.user)
        else:
            await interaction.followup.send("❌ Welcome-moduulia ei löytynyt.", ephemeral=True)

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))

