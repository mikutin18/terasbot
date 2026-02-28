import discord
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
        
        # 🛡️ MODEROINTI & TILA
        embed.add_field(
            name="🛡️ Moderointi & Tila",
            value=(
                "`/tyhjenna [määrä]` - Poista viestejä kanavalta\n"
                "`/jaahy [jäsen] [aika]` - Laita käyttäjä aikalisälle\n"
                "`/potki [jäsen]` - Poista käyttäjä palvelimelta\n"
                "`/tila` - Tarkista botin tekninen kunto ja viive 📊"
            ),
            inline=False
        )
        
        # 🎥 STRIIMI-ILMOITUKSET
        embed.add_field(
            name="🎥 Striimi-ilmoitukset (Twitch & Kick)",
            value=(
                "`/twitch_lisaa [nimi]` - Lisää yksi Twitch-kanava\n"
                "`/twitch_massalisaa [nimet]` - Lisää monta kerralla\n"
                "`/rooli_seurantaan [rooli]` - Lisää koko rooli seurantaan 🚀\n"
                "`/kick_lisaa [nimi]` - Lisää Kick-kanava seurantaan\n"
                "`/twitch_lista` / `/kick_lista` - Näytä ketä seurataan\n"
                "`/poista [nimi]` - Lopeta kanavan seuranta"
            ),
            inline=False
        )
        
        # 🛠️ YHTEISÖ & VIIHDE
        embed.add_field(
            name="🛠️ Yhteisö & Viihde",
            value=(
                "`/kysely [kysymys]` - Luo tyylikäs äänestys 📊\n"
                "`/vankila [@kaveri]` - Heitä joku tyrmään! 🚔\n"
                "`/tikettipaneeli` - Luo asiakaspalvelun avausviesti 🎫\n"
                "**Tervetulokuvat** - Botti piirtää kuvat nappeineen automaattisesti!"
            ),
            inline=False
        )
        
        # ⚙️ ADMIN-ASETUKSET
        embed.add_field(
            name="⚙️ Admin-asetukset",
            value=(
                "`/aseta_tervetuloa [kanava]` - Valitse tervetulokanava\n"
                "`/aseta_jasenrooli [rooli]` - Rooli Jäsen-napista\n"
                "`/aseta_striimaajarooli [rooli]` - Rooli Striimaaja-napista\n"
                "`/massaroolitus [tyyppi]` - Anna rooli kaikille kerralla ⚡\n"
                "`/roolilista [rooli]` - Näytä kaikki roolin omaavat jäsenet\n"
                "`/testaa_tervetuloa` - Kokeile uutta tervetulokuvaa ✨"
            ),
            inline=False
        )
        
        embed.set_footer(text="TeräsBot • Pysyy pystyssä koodilla ja kofeiinilla ⚡")
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tila", description="📊 Näytä botin tekninen tila ja tilastot")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        twitch_maara = await self.bot.twitch_col.count_documents({})
        kick_maara = await self.bot.kick_col.count_documents({})
        palvelimet = len(self.bot.guilds)
        kayttajat = sum(guild.member_count for guild in self.bot.guilds)

        embed = discord.Embed(
            title="📊 TeräsBot - Järjestelmän tila",
            color=discord.Color.green()
        )
        embed.add_field(name="🎥 Seurannat", value=f"Twitch: {twitch_maara}\nKick: {kick_maara}", inline=True)
        embed.add_field(name="🌐 Verkosto", value=f"Palvelimet: {palvelimet}\nKäyttäjät: {kayttajat}", inline=True)
        embed.add_field(name="⚡ Ping", value=f"{round(self.bot.latency * 1000)}ms", inline=True)
        
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Lisää valitun roolin jäsenet Twitch-seurantaan")
    @app_commands.describe(rooli="Valitse rooli, jonka jäsenet lisätään seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        lisatty = 0
        jo_listalla = 0
        for member in rooli.members:
            nimi_lower = member.name.lower()
            exists = await self.bot.twitch_col.find_one({"guild_id": interaction.guild.id, "nimi": nimi_lower})
            if not exists:
                await self.bot.twitch_col.insert_one({
                    "guild_id": interaction.guild.id, 
                    "nimi": nimi_lower, 
                    "lisatty_by": interaction.user.name
                })
                lisatty += 1
            else:
                jo_listalla += 1
        await interaction.followup.send(f"✅ Valmis! Tarkistettu rooli **{rooli.name}**.\n• Lisätty uusia: **{lisatty}**\n• Oli jo listalla: **{jo_listalla}**")

    @app_commands.command(name="aseta_tervetuloa", description="Mihin tervetuloviestit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="Rooli, jonka Jäsen-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli", description="Rooli, jonka Striimaaja-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="massaroolitus", description="Anna asetettu rooli kaikille jäsenille kerralla")
    @app_commands.describe(rooli_tyyppi="Valitse kumpi rooli jaetaan kaikille")
    @app_commands.choices(rooli_tyyppi=[
        app_commands.Choice(name="Jäsen", value="member_role_id"),
        app_commands.Choice(name="Striimaaja", value="streamer_role_id")
    ])
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli_tyyppi: app_commands.Choice[str]):
        await interaction.response.defer(ephemeral=True)
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        if not config or rooli_tyyppi.value not in config:
            return await interaction.followup.send(f"❌ Roolia **{rooli_tyyppi.name}** ei ole vielä asetettu!")
        rooli = interaction.guild.get_role(int(config[rooli_tyyppi.value]))
        if not rooli: return await interaction.followup.send(f"❌ Roolia ei löytynyt.")
        laskuri = 0
        for member in interaction.guild.members:
            if not member.bot and rooli not in member.roles:
                try:
                    await member.add_roles(rooli)
                    laskuri += 1
                except: continue
        await interaction.followup.send(f"✅ Annettiin **{rooli.name}** yhteensä **{laskuri}** jäsenelle.")

    @app_commands.command(name="roolilista", description="Näytä lista kaikista jäsenistä, joilla on tietty rooli")
    async def roolilista(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        jasenet = [m.mention for m in rooli.members]
        if not jasenet: return await interaction.followup.send("Tyhjä lista.")
        txt = ", ".join(jasenet)
        if len(txt) > 1024: txt = txt[:1020] + "..."
        embed = discord.Embed(title=f"Rooli: {rooli.name}", description=f"Yhteensä **{len(jasenet)}**", color=rooli.color)
        embed.add_field(name="Jäsenet", value=txt)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="twitch_lista", description="Näytä seuratut Twitch-kanavat")
    async def twitch_lista(self, interaction: discord.Interaction):
        docs = await self.bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(None)
        txt = "\n".join([f"• {d['nimi']}" for d in docs])
        await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description=txt if txt else "Tyhjä", color=0x9146FF))

    @app_commands.command(name="kick_lista", description="Näytä seuratut Kick-kanavat")
    async def kick_lista(self, interaction: discord.Interaction):
        docs = await self.bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(None)
        txt = "\n".join([f"• {d['nimi']}" for d in docs])
        await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-lista", description=txt if txt else "Tyhjä", color=0x53fc18))

    @app_commands.command(name="poista", description="Poista kanava seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        nimi_lower = nimi.lower()
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi_lower})
        await self.bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi_lower})
        await interaction.response.send_message(f"🗑️ Poistettu: {nimi}")

    @app_commands.command(name="nollaa", description="Tyhjennä seurannat")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await self.bot.kick_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ Kaikki kanavat nollattu.")

    @app_commands.command(name="testaa_tervetuloa", description="Testaa tervetulokuvaa")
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

    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja",
            description="Tässä on kattava listaus kaikista komennoista, joita voit käyttää. Kaikki komennot alkavat vinoviivalla `/`.",
            color=discord.Color.blue()
        )
        
        # 🛡️ MODEROINTI & TILA
        embed.add_field(
            name="🛡️ Moderointi & Tila",
            value=(
                "`/tyhjenna [määrä]` - Poista viestejä kanavalta\n"
                "`/jaahy [jäsen] [aika]` - Laita käyttäjä aikalisälle\n"
                "`/potki [jäsen]` - Poista käyttäjä palvelimelta\n"
                "`/tila` - Tarkista botin tekninen kunto ja viive 📊"
            ),
            inline=False
        )
        
        # 🎥 STRIIMI-ILMOITUKSET
        embed.add_field(
            name="🎥 Striimi-ilmoitukset (Twitch & Kick)",
            value=(
                "`/twitch_lisaa [nimi]` - Lisää yksi Twitch-kanava\n"
                "`/twitch_massalisaa [nimet]` - Lisää monta kerralla\n"
                "`/rooli_seurantaan [rooli]` - Lisää koko rooli seurantaan 🚀\n"
                "`/kick_lisaa [nimi]` - Lisää Kick-kanava seurantaan\n"
                "`/twitch_lista` / `/kick_lista` - Näytä ketä seurataan\n"
                "`/poista [nimi]` - Lopeta kanavan seuranta"
            ),
            inline=False
        )
        
        # 🛠️ YHTEISÖ & VIIHDE
        embed.add_field(
            name="🛠️ Yhteisö & Viihde",
            value=(
                "`/kysely [kysymys]` - Luo tyylikäs äänestys 📊\n"
                "`/vankila [@kaveri]` - Heitä joku tyrmään! 🚔\n"
                "`/tikettipaneeli` - Luo asiakaspalvelun avausviesti 🎫\n"
                "**Tervetulokuvat** - Botti piirtää kuvat nappeineen automaattisesti!"
            ),
            inline=False
        )
        
        # ⚙️ ADMIN-ASETUKSET
        embed.add_field(
            name="⚙️ Admin-asetukset",
            value=(
                "`/aseta_tervetuloa [kanava]` - Valitse tervetulokanava\n"
                "`/aseta_jasenrooli [rooli]` - Rooli Jäsen-napista\n"
                "`/aseta_striimaajarooli [rooli]` - Rooli Striimaaja-napista\n"
                "`/massaroolitus [tyyppi]` - Anna rooli kaikille kerralla ⚡\n"
                "`/roolilista [rooli]` - Näytä kaikki roolin omaavat jäsenet\n"
                "`/testaa_tervetuloa` - Kokeile uutta tervetulokuvaa ✨"
            ),
            inline=False
        )
        
        embed.set_footer(text="TeräsBot • Pysyy pystyssä koodilla ja kofeiinilla ⚡")
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tila", description="📊 Näytä botin tekninen tila ja tilastot")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        twitch_maara = await self.bot.twitch_col.count_documents({})
        kick_maara = await self.bot.kick_col.count_documents({})
        palvelimet = len(self.bot.guilds)
        kayttajat = sum(guild.member_count for guild in self.bot.guilds)

        embed = discord.Embed(
            title="📊 TeräsBot - Järjestelmän tila",
            color=discord.Color.green()
        )
        embed.add_field(name="🎥 Seurannat", value=f"Twitch: {twitch_maara}\nKick: {kick_maara}", inline=True)
        embed.add_field(name="🌐 Verkosto", value=f"Palvelimet: {palvelimet}\nKäyttäjät: {kayttajat}", inline=True)
        embed.add_field(name="⚡ Ping", value=f"{round(self.bot.latency * 1000)}ms", inline=True)
        
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Lisää valitun roolin jäsenet Twitch-seurantaan")
    @app_commands.describe(rooli="Valitse rooli, jonka jäsenet lisätään seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        lisatty = 0
        jo_listalla = 0
        for member in rooli.members:
            nimi_lower = member.name.lower()
            exists = await self.bot.twitch_col.find_one({"guild_id": interaction.guild.id, "nimi": nimi_lower})
            if not exists:
                await self.bot.twitch_col.insert_one({
                    "guild_id": interaction.guild.id, 
                    "nimi": nimi_lower, 
                    "lisatty_by": interaction.user.name
                })
                lisatty += 1
            else:
                jo_listalla += 1
        await interaction.followup.send(f"✅ Valmis! Tarkistettu rooli **{rooli.name}**.\n• Lisätty uusia: **{lisatty}**\n• Oli jo listalla: **{jo_listalla}**")

    @app_commands.command(name="aseta_tervetuloa", description="Mihin tervetuloviestit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="Rooli, jonka Jäsen-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli", description="Rooli, jonka Striimaaja-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="massaroolitus", description="Anna asetettu rooli kaikille jäsenille kerralla")
    @app_commands.describe(rooli_tyyppi="Valitse kumpi rooli jaetaan kaikille")
    @app_commands.choices(rooli_tyyppi=[
        app_commands.Choice(name="Jäsen", value="member_role_id"),
        app_commands.Choice(name="Striimaaja", value="streamer_role_id")
    ])
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli_tyyppi: app_commands.Choice[str]):
        await interaction.response.defer(ephemeral=True)
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        if not config or rooli_tyyppi.value not in config:
            return await interaction.followup.send(f"❌ Roolia **{rooli_tyyppi.name}** ei ole vielä asetettu!")
        rooli = interaction.guild.get_role(int(config[rooli_tyyppi.value]))
        if not rooli: return await interaction.followup.send(f"❌ Roolia ei löytynyt.")
        laskuri = 0
        for member in interaction.guild.members:
            if not member.bot and rooli not in member.roles:
                try:
                    await member.add_roles(rooli)
                    laskuri += 1
                except: continue
        await interaction.followup.send(f"✅ Annettiin **{rooli.name}** yhteensä **{laskuri}** jäsenelle.")

    @app_commands.command(name="roolilista", description="Näytä lista kaikista jäsenistä, joilla on tietty rooli")
    async def roolilista(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        jasenet = [m.mention for m in rooli.members]
        if not jasenet: return await interaction.followup.send("Tyhjä lista.")
        txt = ", ".join(jasenet)
        if len(txt) > 1024: txt = txt[:1020] + "..."
        embed = discord.Embed(title=f"Rooli: {rooli.name}", description=f"Yhteensä **{len(jasenet)}**", color=rooli.color)
        embed.add_field(name="Jäsenet", value=txt)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="twitch_lista", description="Näytä seuratut Twitch-kanavat")
    async def twitch_lista(self, interaction: discord.Interaction):
        docs = await self.bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(None)
        txt = "\n".join([f"• {d['nimi']}" for d in docs])
        await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description=txt if txt else "Tyhjä", color=0x9146FF))

    @app_commands.command(name="kick_lista", description="Näytä seuratut Kick-kanavat")
    async def kick_lista(self, interaction: discord.Interaction):
        docs = await self.bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(None)
        txt = "\n".join([f"• {d['nimi']}" for d in docs])
        await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-lista", description=txt if txt else "Tyhjä", color=0x53fc18))

    @app_commands.command(name="poista", description="Poista kanava seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        nimi_lower = nimi.lower()
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi_lower})
        await self.bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi_lower})
        await interaction.response.send_message(f"🗑️ Poistettu: {nimi}")

    @app_commands.command(name="nollaa", description="Tyhjennä seurannat")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await self.bot.kick_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ Kaikki kanavat nollattu.")

    @app_commands.command(name="testaa_tervetuloa", description="Testaa tervetulokuvaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        self.bot.dispatch('member_join', interaction.user)
        await interaction.response.send_message("✅ Testiviesti laukaistu!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))

