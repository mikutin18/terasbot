import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin kattava käyttöohje")
    async def ohje(self, interaction: discord.Interaction):
        # Luodaan pääembed
        embed = discord.Embed(
            title="🚀 TeräsBot - Hallintapaneeli",
            description="Tervetuloa käyttämään TeräsBottia! Alla on listattu kaikki komennot kategorioittain.",
            color=discord.Color.blue()
        )
        
        # Lisätään pikkukuva (serverin iconi) jos mahdollista
        if interaction.guild.icon:
            embed.set_thumbnail(url=interaction.guild.icon.url)

        # OSION 1: MODEROINTI
        embed.add_field(
            name="🛡️ Moderointi & Turvallisuus",
            value=(
                "`/tyhjenna` - Poista viestejä\n"
                "`/jaahy` - Anna timeoutia\n"
                "`/banni` / `/unban` - Porttikieltohallinta\n"
                "`/kick` - Potki käyttäjä\n"
                "`/vankila` - Heitä tyrmään"
            ),
            inline=False
        )

        # OSIO 2: STRIIMAUS
        embed.add_field(
            name="🎥 Striimaus & Ilmoitukset",
            value=(
                "`/twitch_lisaa` / `/twitch_lista` - Twitch-seuranta\n"
                "`/kick_lisaa` / `/kick_lista` - Kick.com-seuranta\n"
                "`/poista` - Poista seuranta"
            ),
            inline=False
        )

        # OSIO 3: ADMIN & ASETUKSET
        embed.add_field(
            name="⚙️ Järjestelmäasetukset",
            value=(
                "`/aseta_tervetuloa` - Tervetulokanava\n"
                "`/aseta_jasenrooli` - Automaattirooli\n"
                "`/aseta_tikettipiste` - Tikettijärjestelmä\n"
                "`/aseta_ehdotuskanava` - Ehdotukset\n"
                "`/massaroolitus` - Hallitse rooleja"
            ),
            inline=False
        )

        # OSIO 4: EKSTRAT & TESTAUS
        embed.add_field(
            name="🛠️ Työkalut & Testit",
            value=(
                "`/kysely` / `/kysy_nyt` - Kyselyt\n"
                "`/ehdota` - Lähetä ehdotus\n"
                "`/tikettipaneeli` - Luo tikettinappi\n"
                "`/testaa_tervetuloa` - Testaa Welcome-kortti\n"
                "`/testaa_tietokanta` - DB Status"
            ),
            inline=False
        )

        embed.set_footer(text=f"Pyynnöstä: {interaction.user.display_name} • TeräsBot v3.0", icon_url=interaction.user.display_avatar.url)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_tervetuloa", description="🖼️ Aseta kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"welcome_channel_id": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="🎭 Aseta rooli jonka Jäsen-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"member_role_id": rooli.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Testaa yhteys MongoDB-tietokantaan")
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        try:
            config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
            count = len([k for k in config if k not in ["_id", "guild_id"]]) if config else 0
            await interaction.response.send_message(f"✅ Tietokanta OK! Löydetty `{count}` asetusta.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Tietokantavirhe: {str(e)}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
