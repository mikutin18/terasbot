import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin täydellinen ohjekirja")
    async def ohje(self, interaction: discord.Interaction):
        """Siisti ja jäsennelty listaus kaikista komennoista."""
        embed = discord.Embed(
            title="🤖 TeräsBot — Virallinen Ohjekirja",
            description=(
                "Tervetuloa käyttämään TeräsBotia! Alta löydät kaikki käytettävissä olevat komennot kategorioittain.\n\n"
                "**Vinkki:** Kaikki komennot alkavat vinoviivalla `/`."
            ),
            color=0x2d55ff
        )

        embed.add_field(
            name="🛡️ Moderointi & Ylläpito",
            value=(
                "`/tyhjenna` • Poista viestejä massana\n"
                "`/jaahy` • Laita jäsen aikalisälle\n"
                "`/potki` • Poista jäsen palvelimelta\n"
                "`/tila` • Tarkista botin tekninen viive"
            ),
            inline=False
        )

        embed.add_field(
            name="🎥 Striimi-ilmoitukset",
            value=(
                "`/twitch_lisaa` • Lisää uusi Twitch-kanava\n"
                "`/kick_lisaa` • Lisää uusi Kick-kanava\n"
                "`/rooli_seurantaan` • Lisää koko rooli seurantaan 🚀\n"
                "`/poista` • Lopeta kanavan seuranta\n"
                "`/nollaa` • Tyhjennä kaikki listat"
            ),
            inline=False
        )

        embed.add_field(
            name="⚙️ Admin-asetukset",
            value=(
                "`/aseta_kanava` • Valitse ilmoituskanava\n"
                "`/aseta_tervetuloa` • Valitse tervetulokanava\n"
                "`/aseta_jasenrooli` • Määritä jäsen-nappi\n"
                "`/aseta_striimaajarooli` • Määritä striimaaja-nappi\n"
                "`/massaroolitus` • Anna rooli kaikille ⚡\n"
                "`/testaa_tervetuloa` • Testaa tervetuloviestiä ✅"
            ),
            inline=False
        )

        embed.add_field(
            name="🎮 Yhteisö & Viihde",
            value=(
                "`/tikettipaneeli` • Avaa asiakaspalvelu\n"
                "`/kysely` • Luo uusi äänestys\n"
                "`/vankila` • Heitä käyttäjä tyrmään\n"
                "**AI-Assistentti** • Tägää @TeräsBot ja kysy!"
            ),
            inline=False
        )

        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.set_footer(text="TeräsBot — Pysyy pystyssä koodilla ja kofeiinilla", icon_url=self.bot.user.display_avatar.url)

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tila", description="📊 Botin tekninen tila")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        t_m = await self.bot.twitch_col.count_documents({})
        k_m = await self.bot.kick_col.count_documents({})
        embed = discord.Embed(title="📊 Järjestelmän tila", color=discord.Color.green())
        embed.add_field(name="Seurannat", value=f"Twitch: {t_m}\nKick: {k_m}", inline=True)
        embed.add_field(name="Viive", value=f"{round(self.bot.latency * 1000)}ms", inline=True)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Lisää roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        lisatty, jo_listalla = 0, 0
        for m in rooli.members:
            n = m.name.lower()
            ex = await self.bot.twitch_col.find_one({"guild_id": interaction.guild.id, "nimi": n})
            if not ex:
                await self.bot.twitch_col.insert_one({"guild_id": interaction.guild.id, "nimi": n, "lisatty_by": interaction.user.name})
                lisatty += 1
            else: jo_listalla += 1
        await interaction.followup.send(f"✅ Valmis! Tarkistettu: **{rooli.name}**.\nLisätty: {lisatty}\nJo listalla: {jo_listalla}")

    @app_commands.command(name="aseta_tervetuloa", description="Aseta kanava tervetulokuville")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_kanava", description="Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"announcement_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ilmoituskanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="Määritä jäsen-nappi")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli", description="Määritä striimaaja-nappi")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="massaroolitus", description="Anna rooli kaikille jäsenille")
    @app_commands.choices(rooli_tyyppi=[
        app_commands.Choice(name="Jäsen", value="member_role_id"),
        app_commands.Choice(name="Striimaaja", value="streamer_role_id")
    ])
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli_tyyppi: app_commands.Choice[str]):
        await interaction.response.defer(ephemeral=True)
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        if not config or rooli_tyyppi.value not in config:
            return await interaction.followup.send("❌ Roolia ei ole asetettu!")
        rooli = interaction.guild.get_role(int(config[rooli_tyyppi.value]))
        l = 0
        for m in interaction.guild.members:
            if not m.bot and rooli not in m.roles:
                try:
                    await m.add_roles(rooli)
                    l += 1
                except: continue
        await interaction.followup.send(f"✅ Annettiin **{rooli.name}** yhteensä {l} jäsenelle.")

    @app_commands.command(name="poista", description="Lopeta kanavan seuranta")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        n = nimi.lower()
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
        await self.bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
        await interaction.response.send_message(f"🗑️ Poistettu seurannasta: {nimi}")

    @app_commands.command(name="nollaa", description="Tyhjennä kaikki seurantalistat")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await self.bot.kick_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ Kaikki seurannat nollattu tältä palvelimelta.")

    @app_commands.command(name="testaa_tervetuloa", description="✅ Testaa tervetulokuvaa ja nappeja")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        """Laukaisee on_member_join -tapahtuman manuaalisesti testausta varten."""
        self.bot.dispatch('member_join', interaction.user)
        await interaction.response.send_message("🚀 Testiviesti laukaistu! Tarkista tervetulokanava.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
