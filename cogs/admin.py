import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin kattava käyttöohje")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🚀 TeräsBot - Hallintapaneeli",
            description="Tässä on listattu jokainen palvelimelta löytyvä komento kategorioittain.",
            color=discord.Color.blue()
        )
        if interaction.guild.icon:
            embed.set_thumbnail(url=interaction.guild.icon.url)

        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna` • `/jaahy` • `/banni` • `/unban` • `/potki` • `/vankila`", inline=False)
        embed.add_field(name="🎥 Striimaus", value="`/twitch_lisaa` • `/twitch_lista` • `/kick_lisaa` • `/kick_lista` • `/aseta_striimaajarooli` • `/poista`", inline=False)
        embed.add_field(name="⚙️ Admin & Setup", value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_tikettipiste` • `/aseta_ehdotuskanava` • `/aseta_kysymyskanava` • `/massaroolitus`", inline=False)
        embed.add_field(name="🛠️ Ekstrat & Apu", value="`/kysely` • `/kysy_nyt` • `/ehdota` • `/tikettipaneeli` • `/sulje_tiketti` • `/roolilista` • `/testaa_tervehdys` • `/testaa_tietokanta`", inline=False)
        
        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # --- ASETUSKOMENNOT (DATABASE) ---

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

    @app_commands.command(name="aseta_striimaajarooli", description="🎮 Aseta rooli joka annetaan striimin alkaessa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"streamer_role_id": rooli.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="aseta_ehdotuskanava", description="💡 Aseta kanava ehdotuksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_ehdotuskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"suggestion_channel_id": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ehdotuskanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_kysymyskanava", description="❓ Aseta kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kysymyskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"question_channel_id": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kysymyskanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_tikettipiste", description="🎫 Aseta kanava johon tiketit avautuvat")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tikettipiste(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"ticket_log_channel_id": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tikettipiste asetettu: {kanava.mention}")

    # --- TESTAUS JA TYÖKALUT ---

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Tarkista MongoDB-yhteys")
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        try:
            config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
            count = len([k for k in config if k not in ["_id", "guild_id"]]) if config else 0
            await interaction.response.send_message(f"✅ Tietokanta OK! `{count}` asetusta tallennettu.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Tietokantavirhe: {e}", ephemeral=True)

    @app_commands.command(name="testaa_tervehdys", description="🧪 Testaa tervetuloviestiä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervehdys(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        welcome_cog = self.bot.get_cog("Welcome")
        if welcome_cog:
            await welcome_cog.send_welcome_message(interaction.user)
            await interaction.followup.send("✅ Testiviesti lähetetty määritetylle kanavalle!", ephemeral=True)
        else:
            await interaction.followup.send("❌ Welcome-moduulia ei ladattu.", ephemeral=True)

    @app_commands.command(name="massaroolitus", description="👥 Anna rooli kaikille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.send_message(f"⏳ Aloitetaan roolin **{rooli.name}** jakaminen kaikille... (Tämä voi kestää hetken)", ephemeral=True)
        count = 0
        for member in interaction.guild.members:
            if rooli not in member.roles and not member.bot:
                try:
                    await member.add_roles(rooli)
                    count += 1
                except:
                    continue
        await interaction.followup.send(f"✅ Valmis! Rooli annettu `{count}` käyttäjälle.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
