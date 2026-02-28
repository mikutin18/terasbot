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
