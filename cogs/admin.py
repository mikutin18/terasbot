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
        """Listaa kaikki botin 44 komentoa kategorioittain."""
        embed = discord.Embed(
            title="🤖 TeräsBot Ohjekirja", 
            description="Tässä on listaus kaikista saatavilla olevista komennoista.",
            color=0x2d55ff
        )
        
        embed.add_field(name="⚙️ Admin & Asetukset", 
            value="`/synkkaa`, `/restart`, `/aseta_tervetuloa`, `/aseta_ehdotuskanava`, `/aseta_twitchkanava`, `/aseta_kickkanava`, `/aseta_lokikanava`, `/aseta_jasenrooli`, `/aseta_striimaajarooli`, `/massaroolitus`, `/massatwitch`, `/testaa_tietokanta` ", inline=False)
        
        embed.add_field(name="🛡️ Moderointi & Lokit", 
            value="`/tyhjenna`, `/jaahy`, `/potki`, `/banni`, `/unban` (ID:llä)\n*Botti lokittaa automaattisesti viestit ja jäsenliikenteen.*", inline=False)
        
        embed.add_field(name="🎥 Striimit (Twitch & Kick)", 
            value="`/twitch_lisaa`, `/twitch_poista`, `/twitch_lista`, `/kick_lisaa`, `/kick_poista`, `/kick_lista` ", inline=False)
        
        embed.add_field(name="📩 Tiketit & Yhteisö", 
            value="`/tikettipaneeli`, `/sulje_tiketti`, `/ehdota`, `/kysy_nyt`, `/kysely`, `/testaa_tervetuloa`, `/tunnustus` ", inline=False)
        
        embed.add_field(name="🎨 Viihde & Infolaitteet", 
            value="`/vankila`, `/wanted`, `/kayttaja_info`, `/palvelin_info`, `/kasipallo`, `/rakkausmittari`, `/kolikko`, `/noppa`, `/kps`, `/siteeraa`, `/lause`, `/läpsäise` ", inline=False)

        embed.set_footer(text="Yhteensä 44 komentoa | Versio 3.0 | Admin-oikeudet vaaditaan.")
        await interaction.response.send_message(embed=embed)

    # --- ASETUSKOMENNOT ---

    @app_commands.command(name="aseta_striimaajarooli", description="🎨 Valitse rooli, joka annetaan livenä oleville")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_streamer_role(self, interaction: discord.Interaction, rooli: discord.Role):
        """Asettaa roolin, jonka botti antaa automaattisesti striimin ajaksi."""
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"live_role_id": str(rooli.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Live-rooli asetettu: **{rooli.name}**", ephemeral=True)

    @app_commands.command(name="aseta_lokikanava", description="🛡️ Valitse kanava moderointilokeille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_modlog(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"modlog_channel_id": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Moderointilokit ohjattu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_twitchkanava", description="💜 Valitse kanava Twitch-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_twitch_chan(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_channel_id": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Twitch-ilmoitukset ohjattu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_jasenrooli", description="✨ Aseta rooli uusille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_member_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"member_role_id": str(rooli.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**", ephemeral=True)

    # --- JÄRJESTELMÄ ---

    @app_commands.command(name="synkkaa", description="🔄 Päivitä komennot manuaalisesti")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa globaalisti!")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        """Käynnistää botin uudelleen turvallisesti viiveellä."""
        await interaction.response.send_message("🔄 Käynnistetään järjestelmä uudelleen...", ephemeral=True)
        await asyncio.sleep(1) # Varmistaa viestin lähdön ennen sammutusta
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="massatwitch", description="💜 Lisää tietyn roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_twitch(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        twitch_col = self.bot.db["twitch_users"]
        lisatyt = 0
        for jasen in rooli.members:
            if not jasen.bot:
                nimi = jasen.display_name.lower().replace(" ", "")
                exists = await twitch_col.find_one({"guild_id": interaction.guild.id, "twitch_name": nimi})
                if not exists:
                    await twitch_col.insert_one({"guild_id": interaction.guild.id, "twitch_name": nimi, "last_status": "offline"})
                    lisatyt += 1
        await interaction.followup.send(f"✅ Lisätty {lisatyt} jäsentä roolista **{rooli.name}** seurantaan.")

async def setup(bot):
    await bot.add_cog(Admin(bot))
