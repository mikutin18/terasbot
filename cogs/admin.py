import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin KAIKKI käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Ohjekirja",
            description="Kaikki komennot alkavat vinoviivalla `/`.",
            color=discord.Color.blue()
        )
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna` `/jaahy` `/potki` `/tila`", inline=False)
        embed.add_field(name="🎥 Striimit", value="`/twitch_lisaa` `/rooli_seurantaan` `/kick_lisaa` `/poista` `/nollaa`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`/aseta_tervetuloa` `/aseta_kanava` `/aseta_jasenrooli` `/aseta_striimaajarooli` `/massaroolitus` `/roolilista`", inline=False)
        embed.add_field(name="🛠️ Muut", value="`/tikettipaneeli` `/kysely` `/vankila` `/testaa_tervetuloa`", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tila", description="📊 Botin tekninen tila")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        t_m = await self.bot.twitch_col.count_documents({})
        k_m = await self.bot.kick_col.count_documents({})
        embed = discord.Embed(title="📊 Tila", color=discord.Color.green())
        embed.add_field(name="Seurannat", value=f"Twitch: {t_m}\nKick: {k_m}")
        embed.add_field(name="Ping", value=f"{round(self.bot.latency * 1000)}ms")
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Lisää roolin jäsenet seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        l, j = 0, 0
        for m in rooli.members:
            n = m.name.lower()
            ex = await self.bot.twitch_col.find_one({"guild_id": interaction.guild.id, "nimi": n})
            if not ex:
                await self.bot.twitch_col.insert_one({"guild_id": interaction.guild.id, "nimi": n, "lisatty_by": interaction.user.name})
                l += 1
            else: j += 1
        await interaction.followup.send(f"✅ Valmis! Lisätty: {l}, Jo listalla: {j}")

    @app_commands.command(name="aseta_tervetuloa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava: {kanava.mention}")

    @app_commands.command(name="aseta_kanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"announcement_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ilmoituskanava: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli: **{rooli.name}**")

    @app_commands.command(name="massaroolitus")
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
        count = 0
        for m in interaction.guild.members:
            if not m.bot and rooli not in m.roles:
                try:
                    await m.add_roles(rooli)
                    count += 1
                except: continue
        await interaction.followup.send(f"✅ Annettiin **{rooli.name}** {count} jäsenelle.")

    @app_commands.command(name="roolilista")
    async def roolilista(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        j = [m.mention for m in rooli.members]
        txt = ", ".join(j)[:1000] if j else "Ei jäseniä."
        await interaction.followup.send(f"**Rooli: {rooli.name}**\n{txt}")

    @app_commands.command(name="poista")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        n = nimi.lower()
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
        await self.bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
        await interaction.response.send_message(f"🗑️ Poistettu: {nimi}")

    @app_commands.command(name="nollaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await self.bot.kick_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ Kaikki seurannat nollattu.")

    @app_commands.command(name="testaa_tervetuloa")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        self.bot.dispatch('member_join', interaction.user)
        await interaction.response.send_message("✅ Testiviesti laukaistu!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin KAIKKI käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Täydellinen Ohjekirja",
            description="Tässä on listaus kaikista botin ominaisuuksista. Komennot alkavat vinoviivalla `/`.",
            color=discord.Color.blue()
        )
        
        # 🛡️ YLLÄPITO & MODEROINTI
        embed.add_field(
            name="🛡️ Ylläpito & Moderointi",
            value=(
                "`/tyhjenna [määrä]` - Poista viestejä kanavalta\n"
                "`/jaahy [jäsen] [aika]` - Laita käyttäjä aikalisälle\n"
                "`/potki [jäsen]` - Poista käyttäjä palvelimelta\n"
                "`/tila` - Botin tekniset tiedot ja viive 📊"
            ),
            inline=False
        )
        
        # 🎥 STRIIMI-ILMOITUKSET (TWITCH & KICK)
        embed.add_field(
            name="🎥 Striimi-ilmoitukset",
            value=(
                "`/twitch_lisaa [nimi]` - Lisää Twitch-kanava seurantaan\n"
                "`/twitch_massalisaa [nimet]` - Lisää monta kanavaa kerralla\n"
                "`/rooli_seurantaan [rooli]` - Lisää koko roolin väki seurantaan 🚀\n"
                "`/kick_lisaa [nimi]` - Lisää Kick-kanava seurantaan\n"
                "`/twitch_lista` & `/kick_lista` - Näytä seurattavat kanavat\n"
                "`/poista [nimi]` - Lopeta kanavan seuranta\n"
                "`/nollaa` - Tyhjennä kaikki seurantalistat ⚠️"
            ),
            inline=False
        )
        
        # ⚙️ ADMIN-ASETUKSET & AUTOMAATIO
        embed.add_field(
            name="⚙️ Admin-asetukset & Automaatio",
            value=(
                "`/aseta_tervetuloa [kanava]` - Kanava tervetulokuville\n"
                "`/aseta_kanava [kanava]` - Kanava striimi-ilmoituksille\n"
                "`/aseta_rooli [rooli]` - Ping-rooli ilmoituksiin\n"
                "`/aseta_jasenrooli [rooli]` - Rooli Jäsen-napista\n"
                "`/aseta_striimaajarooli [rooli]` - Rooli Striimaaja-napista\n"
                "`/massaroolitus [tyyppi]` - Anna rooli kaikille jäsenille ⚡\n"
                "`/roolilista [rooli]` - Listaa kaikki tietyn roolin omaavat\n"
                "`/testaa_tervetuloa` - Testaa tervetulokuvaa ja nappeja"
            ),
            inline=False
        )
        
        # 🛠️ YHTEISÖ & VIIHDE
        embed.add_field(
            name="🛠️ Yhteisö & Viihde",
            value=(
                "`/tikettipaneeli` - Luo viesti tuki-tikettien avaamiseen 🎫\n"
                "`/kysely [kysymys]` - Luo interaktiivinen äänestys 📊\n"
                "`/vankila [@jäsen]` - Heitä joku tyrmään meemikuvan kera! 🚔\n"
                "**Tervetulokuvat** - Automaattiset kuvat jokaiselle liittyjälle."
            ),
            inline=False
        )
        
        embed.set_footer(text="TeräsBot • Pysyy pystyssä koodilla ja kofeiinilla ⚡")
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        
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
        await interaction.followup.send(f"✅ Valmis! Lisätty: {lisatty}, Jo listalla: {jo_listalla}")

    @app_commands.command(name="aseta_tervetuloa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava: {kanava.mention}")

    @app_commands.command(name="aseta_kanava", description="Kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"announcement_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ilmoituskanava: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli: **{rooli.name}**")

    @app_commands.command(name="massaroolitus")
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
        await interaction.followup.send(f"✅ Annettiin **{rooli.name}** {l} jäsenelle.")

    @app_commands.command(name="poista")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        n = nimi.lower()
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
        await self.bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
        await interaction.response.send_message(f"🗑️ Poistettu: {nimi}")

    @app_commands.command(name="nollaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await self.bot.kick_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ Kaikki seurannat nollattu.")

async def setup(bot):
    await bot.add_cog(Admin(bot))import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja",
            description="Tässä on kattava listaus kaikista komennoista, joita voit käyttää. Kaikki komennot alkavat vinoviivalla `/`.",
            color=discord.Color.blue()
        )
        embed.add_field(
            name="🛡️ Moderointi & Tila",
            value="`/tyhjenna [määrä]`\n`/jaahy [jäsen] [aika]`\n`/potki [jäsen]`\n`/tila` - Tarkista ping 📊",
            inline=False
        )
        embed.add_field(
            name="🎥 Striimi-ilmoitukset",
            value="`/twitch_lisaa`\n`/twitch_massalisaa`\n`/rooli_seurantaan [rooli]` 🚀\n`/poista [nimi]`",
            inline=False
        )
        embed.add_field(
            name="⚙️ Admin-asetukset",
            value="`/aseta_tervetuloa`\n`/aseta_jasenrooli`\n`/aseta_striimaajarooli`\n`/massaroolitus`⚡\n`/roolilista`",
            inline=False
        )
        embed.set_footer(text="TeräsBot ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tila", description="📊 Botin tila")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        twitch_maara = await self.bot.twitch_col.count_documents({})
        kick_maara = await self.bot.kick_col.count_documents({})
        embed = discord.Embed(title="📊 Tilastot", color=discord.Color.green())
        embed.add_field(name="Seurannat", value=f"Twitch: {twitch_maara}\nKick: {kick_maara}", inline=True)
        embed.add_field(name="⚡ Ping", value=f"{round(self.bot.latency * 1000)}ms", inline=True)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        lisatty, jo_listalla = 0, 0
        for member in rooli.members:
            nimi_lower = member.name.lower()
            exists = await self.bot.twitch_col.find_one({"guild_id": interaction.guild.id, "nimi": nimi_lower})
            if not exists:
                await self.bot.twitch_col.insert_one({"guild_id": interaction.guild.id, "nimi": nimi_lower, "lisatty_by": interaction.user.name})
                lisatty += 1
            else: jo_listalla += 1
        await interaction.followup.send(f"✅ Valmis! Lisätty: {lisatty}, Jo listalla: {jo_listalla}")

    @app_commands.command(name="aseta_tervetuloa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="massaroolitus")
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
        laskuri = 0
        for member in interaction.guild.members:
            if not member.bot and rooli not in member.roles:
                try:
                    await member.add_roles(rooli)
                    laskuri += 1
                except: continue
        await interaction.followup.send(f"✅ Annettiin **{rooli.name}** yhteensä **{laskuri}** jäsenelle.")

    @app_commands.command(name="roolilista")
    async def roolilista(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        jasenet = [m.mention for m in rooli.members]
        maara = len(jasenet)
        txt = ", ".join(jasenet)[:1000] if jasenet else "Tyhjä"
        await interaction.followup.send(f"**Rooli: {rooli.name}** ({maara} jäsentä)\n{txt}")

    @app_commands.command(name="testaa_tervetuloa")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        self.bot.dispatch('member_join', interaction.user)
        await interaction.response.send_message("✅ Testiviesti laukaistu!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
