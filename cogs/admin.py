import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Kaikki Komennot", 
            description="Tässä on kattava lista käytettävissä olevista komennoista.",
            color=discord.Color.from_str("#2b2d31")
        )
        
        # Moderointi - Lisätty /unban
        embed.add_field(
            name="🛡️ Moderointi", 
            value="`/tyhjenna` • `/jaahy` • `/banni` • `/unban` • `/kick` • `/vankila`", 
            inline=False
        )
        
        # Striimit - Lisätty /kick_lista
        embed.add_field(
            name="🎥 Striimit", 
            value="`/twitch_lisaa` • `/twitch_lista` • `/kick_lisaa` • `/kick_lista` • `/poista`", 
            inline=False
        )
        
        # Admin & Asetukset - Lisätty /aseta_ehdotuskanava ja /aseta_kysymyskanava
        embed.add_field(
            name="⚙️ Admin & Setup", 
            value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_tikettipiste` • `/aseta_ehdotuskanava` • `/aseta_kysymyskanava` • `/massaroolitus`", 
            inline=False
        )
        
        # Ekstrat & Testaus - Lisätty /ehdota, /kysy_nyt ja testit
        embed.add_field(
            name="🛠️ Ekstrat & Testit", 
            value="`/kysely` • `/kysy_nyt` • `/ehdota` • `/tikettipaneeli` • `/testaa_tietokanta` • `/testaa_tervetuloa`", 
            inline=False
        )
        
        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        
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
