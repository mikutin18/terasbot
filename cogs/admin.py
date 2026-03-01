import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot Ohje", color=discord.Color.from_str("#2b2d31"))
        embed.add_field(name="🛡️ Mod", value="`/tyhjenna` • `/jaahy` • `/banni` • `/kick` • `/vankila`", inline=False)
        embed.add_field(name="🎥 Striimit", value="`/twitch_lisaa` • `/kick_lisaa` • `/poista` • `/kick_lista`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_tikettipiste` • `/massaroolitus`", inline=False)
        embed.add_field(name="🛠️ Ekstrat", value="`/kysely` • `/ehdota` • `/testaa_tietokanta` • `/testaa_tervetuloa`", inline=False)
        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="vankila", description="⛓️ Heitä kaveri virtuaalivankilaan")
    async def vankila(self, interaction: discord.Interaction, jasen: discord.Member):
        embed = discord.Embed(description=f"🚓 **{jasen.display_name}** heitettiin tyrmään!", color=discord.Color.red())
        embed.set_image(url="https://i.imgur.com/x07M6T3.png") 
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_tervetuloa", description="🖼️ Aseta kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="🎭 Aseta rooli jonka Jäsen-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Testaa yhteys MongoDB-tietokantaan")
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        count = len([k for k in config if k not in ["_id", "guild_id"]]) if config else 0
        await interaction.response.send_message(f"✅ Tietokanta OK! Löydetty `{count}` asetusta.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))import discord
from discord.ext import commands
from discord import app_commands
import datetime

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        """Täsmälleen kuvakaappausten mukainen ohjeistus."""
        embed = discord.Embed(
            title="🤖 TeräsBot Ohje", 
            color=discord.Color.from_str("#2b2d31")
        )
        
        # 🛡️ Mod
        embed.add_field(
            name="🛡️ Mod", 
            value="`/tyhjenna` • `/jaahy` • `/banni` • `/unban` • `/vankila` • `/kick`", 
            inline=False
        )
        
        # 🎥 Striimit
        embed.add_field(
            name="🎥 Striimit", 
            value="`/twitch_lisaa` • `/kick_lisaa` • `/poista` • `/twitch_lista` • `/kick_lista`", 
            inline=False
        )
        
        # ⚙️ Admin
        embed.add_field(
            name="⚙️ Admin", 
            value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_tikettipiste` • `/massaroolitus` • `/aseta_ehdotuskanava` • `/aseta_kysymyskanava`", 
            inline=False
        )
        
        # 🛠️ Ekstrat
        embed.add_field(
            name="🛠️ Ekstrat", 
            value="`/kysely` • `/ehdota` • `/kysy_nyt` • `/testaa_tietokanta` • `/testaa_tervetuloa`", 
            inline=False
        )

        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # --- MODEROINTI (Valikosta löytyvät) ---

    @app_commands.command(name="vankila", description="⛓️ Heitä kaveri virtuaalivankilaan")
    async def vankila(self, interaction: discord.Interaction, jasen: discord.Member):
        """Toteuttaa kuvassa näkyvän vankila-efektin."""
        embed = discord.Embed(
            title=f"🚨 {jasen.display_name} heitettiin tyrmään!",
            description="Miettimään tekojaan! ⛓️",
            color=discord.Color.red()
        )
        # Tähän tulisi linkki vankila-grafiikkaasi
        embed.set_image(url="https://i.imgur.com/x07M6T3.png") 
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="unban", description="🔓 Poista porttikielto ID:llä")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str):
        user = await self.bot.fetch_user(int(kayttaja_id))
        await interaction.guild.unban(user)
        await interaction.response.send_message(f"🔓 Porttikielto poistettu: **{user.name}**")

    # --- ASETUKSET (Valikosta löytyvät) ---

    @app_commands.command(name="aseta_tikettipiste", description="📍 Luo viesti, josta voi avata tikettejä")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tikettipiste(self, interaction: discord.Interaction):
        from cogs.tiketti import TikettiAvaus
        embed = discord.Embed(
            title="🎫 Asiakaspalvelu",
            description="Paina nappia avataksesi uuden tiketin.",
            color=discord.Color.blue()
        )
        await interaction.channel.send(embed=embed, view=TikettiAvaus())
        await interaction.response.send_message("✅ Tikettipiste asetettu!", ephemeral=True)

    @app_commands.command(name="aseta_ehdotuskanava", description="💡 Määritä kanava ehdotuksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_ehdotuskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"suggestion_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ehdotuskanava: {kanava.mention}")

    @app_commands.command(name="aseta_kysymyskanava", description="❓ Määritä kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kysymyskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"question_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Kysymyskanava: {kanava.mention}")

    # --- TESTAUS ---

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Testaa yhteys MongoDB-tietokantaan")
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        """Vastaa kuvassa näkyvää tietokantatestiä."""
        try:
            config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
            settings_count = len(config) - 1 if config else 0
            await interaction.response.send_message(
                f"✅ **Tietokantayhteys kunnossa!** Löydetty `{settings_count}` palvelimen asetukset.", 
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe tietokannassa: {e}", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="🧪 Simuloi tervetuloviestin lähetystä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        welcome_cog = self.bot.get_cog("Welcome")
        if welcome_cog:
            await welcome_cog.on_member_join(interaction.user)
            await interaction.response.send_message("🧪 Tervetulotesti lähetetty!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))import discord
from discord.ext import commands
from discord import app_commands
import datetime

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        """Täsmälleen kuvakaappausten mukainen ohjeistus."""
        embed = discord.Embed(
            title="🤖 TeräsBot Ohje", 
            color=discord.Color.from_str("#2b2d31")
        )
        
        # 🛡️ Mod
        embed.add_field(
            name="🛡️ Mod", 
            value="`/tyhjenna` • `/jaahy` • `/banni` • `/unban` • `/vankila` • `/kick`", 
            inline=False
        )
        
        # 🎥 Striimit
        embed.add_field(
            name="🎥 Striimit", 
            value="`/twitch_lisaa` • `/kick_lisaa` • `/poista` • `/twitch_lista` • `/kick_lista`", 
            inline=False
        )
        
        # ⚙️ Admin
        embed.add_field(
            name="⚙️ Admin", 
            value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_tikettipiste` • `/massaroolitus` • `/aseta_ehdotuskanava` • `/aseta_kysymyskanava`", 
            inline=False
        )
        
        # 🛠️ Ekstrat
        embed.add_field(
            name="🛠️ Ekstrat", 
            value="`/kysely` • `/ehdota` • `/kysy_nyt` • `/testaa_tietokanta` • `/testaa_tervetuloa`", 
            inline=False
        )

        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # --- MODEROINTI (Valikosta löytyvät) ---

    @app_commands.command(name="vankila", description="⛓️ Heitä kaveri virtuaalivankilaan")
    async def vankila(self, interaction: discord.Interaction, jasen: discord.Member):
        """Toteuttaa kuvassa näkyvän vankila-efektin."""
        embed = discord.Embed(
            title=f"🚨 {jasen.display_name} heitettiin tyrmään!",
            description="Miettimään tekojaan! ⛓️",
            color=discord.Color.red()
        )
        # Tähän tulisi linkki vankila-grafiikkaasi
        embed.set_image(url="https://i.imgur.com/x07M6T3.png") 
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="unban", description="🔓 Poista porttikielto ID:llä")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str):
        user = await self.bot.fetch_user(int(kayttaja_id))
        await interaction.guild.unban(user)
        await interaction.response.send_message(f"🔓 Porttikielto poistettu: **{user.name}**")

    # --- ASETUKSET (Valikosta löytyvät) ---

    @app_commands.command(name="aseta_tikettipiste", description="📍 Luo viesti, josta voi avata tikettejä")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tikettipiste(self, interaction: discord.Interaction):
        from cogs.tiketti import TikettiAvaus
        embed = discord.Embed(
            title="🎫 Asiakaspalvelu",
            description="Paina nappia avataksesi uuden tiketin.",
            color=discord.Color.blue()
        )
        await interaction.channel.send(embed=embed, view=TikettiAvaus())
        await interaction.response.send_message("✅ Tikettipiste asetettu!", ephemeral=True)

    @app_commands.command(name="aseta_ehdotuskanava", description="💡 Määritä kanava ehdotuksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_ehdotuskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"suggestion_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ehdotuskanava: {kanava.mention}")

    @app_commands.command(name="aseta_kysymyskanava", description="❓ Määritä kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kysymyskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"question_channel": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Kysymyskanava: {kanava.mention}")

    # --- TESTAUS ---

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Testaa yhteys MongoDB-tietokantaan")
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        """Vastaa kuvassa näkyvää tietokantatestiä."""
        try:
            config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
            settings_count = len(config) - 1 if config else 0
            await interaction.response.send_message(
                f"✅ **Tietokantayhteys kunnossa!** Löydetty `{settings_count}` palvelimen asetukset.", 
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe tietokannassa: {e}", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="🧪 Simuloi tervetuloviestin lähetystä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        welcome_cog = self.bot.get_cog("Welcome")
        if welcome_cog:
            await welcome_cog.on_member_join(interaction.user)
            await interaction.response.send_message("🧪 Tervetulotesti lähetetty!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))


