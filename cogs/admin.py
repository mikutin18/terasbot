import discord
from discord.ext import commands
from discord import app_commands
import sys
import os
import asyncio

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin virallinen ohjekirja")
    async def ohje(self, interaction: discord.Interaction):
        """Listaa kaikki botin 30+ komentoa kategorioittain."""
        embed = discord.Embed(
            title="🤖 TeräsBot Ohjekirja", 
            description="Tässä on listaus kaikista saatavilla olevista komennoista.",
            color=0x2d55ff
        )
        
        embed.add_field(name="⚙️ Admin & Asetukset", 
            value="`/synkkaa`, `/aseta_tervetuloa`, `/aseta_ehdotuskanava`, `/aseta_kysymyskanava`, `/aseta_jasenrooli`, `/aseta_striimaajarooli`, `/aseta_twitchkanava`, `/aseta_kickkanava`, `/massaroolitus`, `/testaa_tietokanta`, `/restart`")
        
        embed.add_field(name="🛡️ Moderointi", 
            value="`/tyhjenna`, `/jaahy`, `/potki`, `/banni`, `/unban` (ID:llä)", inline=False)
        
        embed.add_field(name="🎥 Striimit (Twitch & Kick)", 
            value="`/twitch_lisaa`, `/twitch_poista`, `/twitch_lista`, `/kick_lisaa`, `/kick_poista`, `/kick_lista`", inline=False)
        
        embed.add_field(name="📩 Tiketit & Yhteisö", 
            value="`/aseta_tiketti`, `/sulje`, `/lisaa_kayttaja`, `/ehdota`, `/kysy_nyt`, `/kysely` (Kultainen äänestys)", inline=False)
        
        embed.add_field(name="🎨 Viihde & Infolaitteet", 
            value="`/vankila`, `/wanted`, `/tila`, `/kayttaja_info`, `/palvelin_info`, `/testaa_tervehdys`", inline=False)

        embed.set_footer(text="Vinkki: Admin-komennot vaativat järjestelmänvalvojan oikeudet.")
        await interaction.response.send_message(embed=embed)

    # --- JÄRJESTELMÄKOMENNOT ---

    @app_commands.command(name="synkkaa", description="🔄 Päivitä kaikki komennot manuaalisesti Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa globaalisti!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe synkronoinnissa: {e}")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 TeräsBot käynnistyy uudelleen...", ephemeral=True)
        await asyncio.sleep(1)
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Tarkista yhteys tietokantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_db(self, interaction: discord.Interaction):
        try:
            await self.bot.db_client.admin.command('ping')
            await interaction.response.send_message("✅ Tietokantayhteys (MongoDB) on kunnossa!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Tietokantavirhe: {e}", ephemeral=True)

    # --- KANAVA-ASETUKSET ---

    @app_commands.command(name="aseta_tervetuloa", description="👋 Valitse kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"welcome_channel_id": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_twitchkanava", description="💜 Valitse kanava Twitch-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_twitch_chan(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_channel_id": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Twitch-ilmoitukset ohjattu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_kickkanava", description="💚 Valitse kanava Kick-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_kick_chan(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kick_channel_id": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kick-ilmoitukset ohjattu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_ehdotuskanava", description="💡 Valitse kanava ehdotuksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_suggest(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"suggest_channel_id": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ehdotukset ohjattu: {kanava.mention}", ephemeral=True)

    # --- ROOLI-ASETUKSET ---

    @app_commands.command(name="aseta_jasenrooli", description="✨ Valitse rooli jonka uudet jäsenet saavat")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_member_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"member_role_id": str(rooli.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**", ephemeral=True)

    @app_commands.command(name="massaroolitus", description="👥 Anna jäsenrooli kaikille joilla sitä ei vielä ole")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_role(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        role_id = conf.get("member_role_id") if conf else None
        
        if not role_id:
            return await interaction.followup.send("❌ Jäsenroolia ei ole asetettu! Käytä ensin `/aseta_jasenrooli`.")

        rooli = interaction.guild.get_role(int(role_id))
        if not rooli:
            return await interaction.followup.send("❌ Asetettua roolia ei löytynyt.")

        laskuri = 0
        for member in interaction.guild.members:
            if rooli not in member.roles and not member.bot:
                try:
                    await member.add_roles(rooli)
                    laskuri += 1
                except:
                    continue
        
        await interaction.followup.send(f"✅ Massaroolitus valmis! Rooli annettu {laskuri} jäsenelle.")

async def setup(bot):
    await bot.add_cog(Admin(bot))
