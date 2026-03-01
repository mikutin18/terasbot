import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot Ohje", color=discord.Color.from_str("#2b2d31"))
        
        # Nämä tekstit ovat vain ohjeita, ne eivät aiheuta duplikaatti-virheitä
        embed.add_field(name="🛡️ Mod", value="`/tyhjenna` • `/jaahy` • `/banni` • `/kick` • `/vankila`", inline=False)
        embed.add_field(name="🎥 Striimit", value="`/twitch_lisaa` • `/kick_lisaa` • `/poista` • `/kick_lista`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_tikettipiste` • `/massaroolitus`", inline=False)
        embed.add_field(name="🛠️ Ekstrat", value="`/kysely` • `/ehdota` • `/testaa_tietokanta` • `/testaa_tervetuloa`", inline=False)
        
        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # POISTETTU: /vankila (koska se löytyy jo muualta ja aiheutti virheen)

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
            if config:
                count = len([k for k in config if k not in ["_id", "guild_id"]])
            else:
                count = 0
            await interaction.response.send_message(f"✅ Tietokanta OK! Löydetty `{count}` asetusta.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Tietokantavirhe: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))import discord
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
            if config:
                # Lasketaan asetukset ilman teknisiä ID-kenttiä
                count = len([k for k in config if k not in ["_id", "guild_id"]])
            else:
                count = 0
            await interaction.response.send_message(f"✅ Tietokanta OK! Löydetty `{count}` asetusta.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Tietokantavirhe: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))

