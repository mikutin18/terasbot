import discord
from discord.ext import commands
from discord import app_commands
import datetime
import asyncio

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        """Täydellinen ohjekirja joka vastaa botin kaikkia komentoja."""
        embed = discord.Embed(
            title="🤖 TeräsBot Ohje", 
            color=discord.Color.from_str("#2b2d31")
        )
        
        embed.add_field(
            name="🛡️ Mod", 
            value="`/tyhjenna` • `/jaahy` • `/banni` • `/unban` • `/vankila` • `/kick`", 
            inline=False
        )
        
        embed.add_field(
            name="🎥 Striimit", 
            value="`/twitch_lisaa` • `/kick_lisaa` • `/poista` • `/twitch_lista` • `/kick_lista`", 
            inline=False
        )
        
        embed.add_field(
            name="⚙️ Admin", 
            value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_tikettipiste` • `/massaroolitus`", 
            inline=False
        )
        
        embed.add_field(
            name="🛠️ Ekstrat", 
            value="`/kysely` • `/ehdota` • `/testaa_tietokanta` • `/testaa_tervetuloa`", 
            inline=False
        )

        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # --- MODEROINTI ---

    @app_commands.command(name="kick", description="Poista käyttäjä palvelimelta")
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä"):
        await jasen.kick(reason=syy)
        await interaction.response.send_message(f"👞 **{jasen.display_name}** on potkittu. Syy: {syy}")

    @app_commands.command(name="unban", description="Poista porttikielto ID:llä")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str):
        user = await self.bot.fetch_user(int(kayttaja_id))
        await interaction.guild.unban(user)
        await interaction.response.send_message(f"🔓 Porttikielto poistettu käyttäjältä **{user.name}**")

    @app_commands.command(name="vankila", description="Heitä kaveri virtuaalivankilaan")
    async def vankila(self, interaction: discord.Interaction, jasen: discord.Member):
        embed = discord.Embed(
            description=f"🚨 **{jasen.display_name}** heitettiin tyrmään miettimään tekojaan!",
            color=discord.Color.red()
        )
        # Tässä käytetään kuvassa näkyvää vankila-efektiä (olettaen että kuva on paikallinen tai URL)
        embed.set_image(url="https://i.imgur.com/your_prison_image.png") 
        await interaction.response.send_message(embed=embed)

    # --- ADMIN ASETUKSET ---

    @app_commands.command(name="aseta_tikettipiste", description="Luo viesti, josta voi avata tikettejä")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tikettipiste(self, interaction: discord.Interaction):
        from cogs.tiketti import TikettiAvaus
        embed = discord.Embed(
            title="🎫 Asiakaspalvelu",
            description="Paina alla olevaa nappia avataksesi uuden tukipyynnön.",
            color=discord.Color.blue()
        )
        await interaction.channel.send(embed=embed, view=TikettiAvaus())
        await interaction.response.send_message("✅ Tikettipiste luotu!", ephemeral=True)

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

    # --- TESTAUSTYÖKALUT ---

    @app_commands.command(name="testaa_tietokanta", description="Testaa yhteys MongoDB-tietokantaan")
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        try:
            # Yritetään hakea asetukset
            config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
            set_count = len(config) if config else 0
            await interaction.response.send_message(
                f"✅ Tietokantayhteys kunnossa! Löydetty `{set_count}` palvelimen asetukset.", 
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(f"❌ Tietokantavirhe: {e}", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="Simuloi tervetuloviesti")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        welcome_cog = self.bot.get_cog("Welcome")
        if welcome_cog:
            await welcome_cog.on_member_join(interaction.user)
            await interaction.response.send_message("✨ Testiviesti lähetetty!", ephemeral=True)

    # --- YHTEISÖ ---

    @app_commands.command(name="ehdota", description="Lähetä ehdotus yhteisölle")
    async def ehdota(self, interaction: discord.Interaction, ehdotus: str):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        channel_id = config.get("suggestion_channel_id") if config else None
        
        if not channel_id:
            return await interaction.response.send_message("❌ Ehdotuskanavaa ei ole asetettu!", ephemeral=True)
            
        channel = self.bot.get_channel(channel_id)
        embed = discord.Embed(title="💡 Uusi ehdotus", description=ehdotus, color=discord.Color.gold())
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        
        msg = await channel.send(embed=embed)
        await msg.add_reaction("👍")
        await msg.add_reaction("👎")
        await interaction.response.send_message("✅ Ehdotus lähetetty!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
