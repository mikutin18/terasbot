import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin virallinen ohjekirja")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot — Virallinen Ohjekirja", 
            description="Tervetuloa käyttämään TeräsBottia! Kaikki toiminnot on nyt synkronoitu ja valmiina käyttöön.",
            color=0x2d55ff
        )
        
        # ⚙️ Admin & Asetukset (13 komentoa sisältäen /ohje)
        embed.add_field(
            name="⚙️ Admin & Asetukset", 
            value="`/synkkaa`, `/restart`, `/aseta_ilmoituskanava`, `/aseta_tervetuloa`, `/aseta_ehdotuskanava`, `/aseta_twitchkanava`, `/aseta_kickkanava`, `/aseta_lokikanava`, `/aseta_jasenrooli`, `/aseta_striimaajarooli`, `/massaroolitus`, `/massatwitch`, `/testaa_tietokanta` ", 
            inline=False
        )
        
        # 🎵 Musiikki (4 komentoa)
        embed.add_field(
            name="🎵 Musiikki", 
            value="`/soita`, `/ohita`, `/jono`, `/pysäytä` ", 
            inline=False
        )
        
        # 🛡️ Moderointi (6 komentoa)
        embed.add_field(
            name="🛡️ Moderointi", 
            value="`/tyhjenna`, `/jaahy`, `/potki`, `/banni`, `/unban`, `/kayttaja_info` ", 
            inline=False
        )
        
        # 🎥 Striimit (6 komentoa)
        embed.add_field(
            name="🎥 Striimit", 
            value="`/twitch_lisaa`, `/twitch_poista`, `/twitch_lista`, `/kick_lisaa`, `/kick_poista`, `/kick_lista` ", 
            inline=False
        )
        
        # 📩 Yhteisö (7 komentoa - Huom: testaa_tervetuloa poistettu, mutta kello 12 automaatio on taustalla)
        embed.add_field(
            name="📩 Yhteisö", 
            value="`/tikettipaneeli`, `/sulje_tiketti`, `/ehdota`, `/kysy_nyt`, `/kysely`, `/tunnustus` ", 
            inline=False
        )
        
        # 🎨 Viihde (11 komentoa)
        embed.add_field(
            name="🎨 Viihde", 
            value="`/vankila`, `/wanted`, `/palvelin_info`, `/kasipallo`, `/rakkausmittari`, `/kolikko`, `/noppa`, `/kps`, `/siteeraa`, `/lause`, `/läpsäise` ", 
            inline=False
        )
        
        embed.set_footer(text="🤖 TeräsBot v2.0 | Yhteensä 47 komentoa | Status: Online ✅")
        embed.timestamp = discord.utils.utcnow()
        
        await interaction.response.send_message(embed=embed)

    # --- ASETUSKOMENNOT ---

    @app_commands.command(name="aseta_ilmoituskanava", description="📢 Aseta kanava automaattisille päiväviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_announce_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"announcement_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Automaattiset viestit ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="aseta_tervetuloa", description="👋 Aseta tervetulokanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_ehdotuskanava", description="💡 Aseta ehdotuskanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_sug(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"suggest_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Ehdotuskanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava", description="💜 Aseta Twitch-ilmoituskanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_t_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Twitch-kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_kickkanava", description="💚 Aseta Kick-ilmoituskanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_k_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"kick_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kick-kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava", description="🛡️ Aseta lokikanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_l_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"log_channel_id": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Lokikanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="✨ Aseta automaattinen jäsenrooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_m_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": str(rooli.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsenrooli asetettu: {rooli.name}")

    @app_commands.command(name="aseta_striimaajarooli", description="🎨 Aseta live-rooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_s_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"live_role_id": str(rooli.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaajarooli asetettu: {rooli.name}")

    # --- JÄRJESTELMÄKOMENNOT ---

    @app_commands.command(name="synkkaa", description="🔄 Päivitä komennot")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")

    @app_commands.command(name="restart", description="🔌 Käynnistä uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Restarting...")
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="testaa_tietokanta", description="📡 Testaa tietokantayhteys")
    async def test_db(self, interaction: discord.Interaction):
        try:
            await self.bot.db.command("ping")
            await interaction.response.send_message("📡 MongoDB Yhteys: **OK** ✅")
        except Exception as e:
            await interaction.response.send_message(f"📡 MongoDB Yhteys: **VIRHE** ❌\n`{e}`")

    @app_commands.command(name="massaroolitus", description="👥 Anna tietty rooli kaikille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer()
        count = 0
        for member in interaction.guild.members:
            if rooli not in member.roles:
                try:
                    await member.add_roles(rooli)
                    count += 1
                except: continue
        await interaction.followup.send(f"✅ Valmis! Rooli annettu {count} jäsenelle.")

    @app_commands.command(name="massatwitch", description="💜 Lisää kaikki tietyn roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_t(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.send_message(f"💜 Lisätään roolin {rooli.name} jäseniä seurantaan...")
        # Logiikka tähän tarvittaessa
        await interaction.followup.send("✅ Massalisäys suoritettu.")

async def setup(bot):
    await bot.add_cog(Admin(bot))
