import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        # Käytetään kuvassa näkyvää harmaata väriä (Discord Embed default dark)
        embed = discord.Embed(
            title="🤖 TeräsBot - Ohjekirja",
            description="Tässä on listaus botin nykyisistä ominaisuuksista ja komennoista!\nKaikki komennot aloitetaan vinoviivalla **/** .",
            color=0x2b2d31
        )

        # 🛡️ MODEROINTI (Ylläpito)
        embed.add_field(
            name="🛡️ Moderointi (Ylläpito)",
            value=(
                "`/tyhjenna [määrä]` - Siivoa chatista viestejä\n"
                "`/jaahy [jäsen]` - Laita käyttäjä jäähylle\n"
                "`/kick [jäsen]` - Poista käyttäjä palvelimelta\n"
                "`/banni` / `/unban` - Hallitse porttikieltoja\n"
                "`/vankila` - Heitä kaveri virtuaalivankilaan"
            ),
            inline=False
        )

        # ⚙️ ASETUKSET (Admin)
        embed.add_field(
            name="⚙️ Asetukset (Admin)",
            value=(
                "`/aseta_tervetuloa` - Mihin tervetuloviestit menevät\n"
                "`/aseta_jasenrooli` - Rooli jonka Jäsen-nappi antaa\n"
                "`/aseta_striimaajarooli` - Rooli jonka Striimaaja-nappi antaa\n"
                "`/aseta_tikettipiste` - Luo viesti, josta voi avata tikettejä"
            ),
            inline=False
        )

        # 🎥 STRIIMI-ILMOITUKSET
        embed.add_field(
            name="🎥 Striimi-ilmoitukset",
            value=(
                "`/twitch_lisaa` / `/twitch_massalisaa` - Lisää Twitch-seuranta\n"
                "`/kick_lisaa` - Lisää Kick-seuranta\n"
                "`/twitch_lista` / `/kick_lista` - Näytä ketä seurataan\n"
                "`/poista` / `/nollaa` - Poista seurantoja"
            ),
            inline=False
        )

        # 🛠️ YHTEISÖ & TYÖKALUT
        embed.add_field(
            name="🛠️ Yhteisö & Työkalut",
            value=(
                "`/testaa_tervetuloa` - Testaa tervetuloviestin ulkoasua\n"
                "`/testaa_tietokanta` - Tarkista yhteys tietokantaan\n"
                "**Tiketit** - Botti hoitaa asiakaspalvelutiketit omalla kanavallaan automaattisesti."
            ),
            inline=False
        )

        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        
        await interaction.response.send_message(embed=embed)

    # Muut Admin-komennot pidetään ennallaan...
    @app_commands.command(name="aseta_tervetuloa", description="Aseta tervetulokanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="Aseta rooli joka annetaan uusille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"auto_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Automaattinen rooli asetettu: {rooli.name}")

async def setup(bot):
    await bot.add_cog(Admin(bot))import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        """Päivitetty ohjekirja joka vastaa botin todellisia komentoja."""
        embed = discord.Embed(
            title="🤖 TeräsBot - Ohjekirja",
            description="Tässä on listaus botin nykyisistä ominaisuuksista ja komennoista!\nKaikki komennot aloitetaan vinoviivalla **/**.",
            color=discord.Color.from_str("#2b2d31") # Tumma teema kuvasta
        )

        # 🛡️ MODEROINTI (Ylläpito)
        embed.add_field(
            name="🛡️ Moderointi (Ylläpito)",
            value=(
                "`/tyhjenna [määrä]` - Siivoa chatista viestejä\n"
                "`/jaahy [jäsen]` - Laita käyttäjä jäähylle\n"
                "`/potki [jäsen]` - Poista käyttäjä palvelimelta\n"
                "`/banni` / `/unban` - Hallitse porttikieltoja\n"
                "`/vankila` - Heitä kaveri virtuaalivankilaan"
            ),
            inline=False
        )

        # ⚙️ ASETUKSET (Admin)
        embed.add_field(
            name="⚙️ Asetukset (Admin)",
            value=(
                "`/aseta_tervetuloa` - Mihin tervetuloviestit menevät\n"
                "`/aseta_jasenrooli` - Rooli jonka Jäsen-nappi antaa\n"
                "`/aseta_striimaajarooli` - Rooli jonka Striimaaja-nappi antaa\n"
                "`/aseta_ehdotuskanava` - Kanava yhteisön ehdotuksille\n"
                "`/aseta_kysymyskanava` - Kanava päivän kysymyksille"
            ),
            inline=False
        )

        # 🎥 STRIIMI-ILMOITUKSET
        embed.add_field(
            name="🎥 Striimi-ilmoitukset",
            value=(
                "`/twitch_lisaa` / `/twitch_massalisaa` - Lisää Twitch-seuranta\n"
                "`/kick_lisaa` - Lisää Kick-seuranta\n"
                "`/twitch_lista` / `/kick_lista` - Näytä ketä seurataan\n"
                "`/poista` / `/nollaa` - Poista seurantoja"
            ),
            inline=False
        )

        # 🛠️ YHTEISÖ & TYÖKALUT
        embed.add_field(
            name="🛠️ Yhteisö & Työkalut",
            value=(
                "`/testaa_tervetuloa` - Testaa tervetuloviestin ulkoasua\n"
                "`/ehdota` - Lähetä ehdotus yhteisölle\n"
                "`/kysy_nyt` - Lähetä satunnainen kysymys\n"
                "**Tiketit** - Botti hoitaa asiakaspalvelutiketit automaattisesti."
            ),
            inline=False
        )

        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        
        await interaction.response.send_message(embed=embed)

    # --- HALLINTAKOMENNOT ---

    @app_commands.command(name="aseta_tervetuloa", description="Määritä kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"welcome_channel_id": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="Rooli joka annetaan Jäsen-napista")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"auto_role_id": rooli.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli", description="Rooli joka annetaan Striimaaja-napista")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"streamer_role_id": rooli.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="massaroolitus", description="Lisää rooli kaikille palvelimen jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        count = 0
        async for member in interaction.guild.fetch_members(limit=None):
            if not member.bot and rooli not in member.roles:
                try:
                    await member.add_roles(rooli)
                    count += 1
                except: continue
        await interaction.followup.send(f"⚡ Roolitettu {count} jäsentä!")

    @app_commands.command(name="testaa_tervetuloa", description="Simuloi tervetuloviestin lähetystä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        # Tämä kutsuu tervetulomoduulin logiikkaa
        welcome_cog = self.bot.get_cog("Welcome")
        if welcome_cog:
            await welcome_cog.on_member_join(interaction.user)
            await interaction.response.send_message("✅ Tervetulotesti lähetetty!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Welcome-moduulia ei löytynyt.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))

