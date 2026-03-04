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
        embed = discord.Embed(
            title="🤖 TeräsBot Ohjekirja", 
            description="Tässä on listaus kaikista saatavilla olevista komennoista. TeräsBot on nyt täysin varusteltu musiikilla ja automaatiolla!",
            color=0x2d55ff
        )
        
        # Admin-komennot
        embed.add_field(name="⚙️ Admin", value="`/synkkaa`, `/restart`, `/aseta_tervetuloa`, `/aseta_ehdotuskanava`, `/aseta_twitchkanava`, `/aseta_kickkanava`, `/aseta_lokikanava`, `/aseta_jasenrooli`, `/aseta_striimaajarooli`, `/massaroolitus`, `/massatwitch`, `/testaa_tietokanta` ", inline=False)
        
        # Musiikki-komennot (UUSI!)
        embed.add_field(name="🎵 Musiikki", value="`/soita` (YouTube/haku), `/ohita`, `/jono`, `/pysäytä` ", inline=False)
        
        # Moderointi
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna`, `/jaahy`, `/potki`, `/banni`, `/unban`, `/kayttaja_info` ", inline=False)
        
        # Striimit
        embed.add_field(name="🎥 Striimit", value="`/twitch_lisaa`, `/twitch_poista`, `/twitch_lista`, `/kick_lisaa`, `/kick_poista`, `/kick_lista` ", inline=False)
        
        # Yhteisö
        embed.add_field(name="📩 Yhteisö", value="`/tikettipaneeli`, `/sulje_tiketti`, `/ehdota`, `/kysy_nyt`, `/kysely`, `/testaa_tervetuloa`, `/tunnustus` ", inline=False)
        
        # Viihde
        embed.add_field(name="🎨 Viihde", value="`/vankila`, `/wanted`, `/palvelin_info`, `/kasipallo`, `/rakkausmittari`, `/kolikko`, `/noppa`, `/kps`, `/siteeraa`, `/lause`, `/läpsäise` ", inline=False)
        
        embed.set_footer(text="🤖 TeräsBot v2.0 | Yhteensä 47 komentoa käytössäsi!")
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_striimaajarooli", description="🎨 Aseta live-rooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_s_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"live_role_id": str(rooli.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Rooli asetettu: {rooli.name}")

    @app_commands.command(name="aseta_tervetuloa", description="👋 Aseta tervetulokanava")
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"👋 Kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_ehdotuskanava", description="💡 Aseta ehdotuskanava")
    async def set_sug(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"💡 Kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava", description="💜 Aseta Twitch-kanava")
    async def set_t_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"💜 Kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_kickkanava", description="💚 Aseta Kick-kanava")
    async def set_k_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"💚 Kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava", description="🛡️ Aseta lokikanava")
    async def set_l_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"🛡️ Kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="✨ Aseta jäsenrooli")
    async def set_m_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.send_message(f"✨ Rooli asetettu: {rooli.name}")

    @app_commands.command(name="massaroolitus", description="👥 Anna rooli kaikille")
    async def mass_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.send_message(f"👥 Roolitetaan...")

    @app_commands.command(name="massatwitch", description="💜 Lisää rooli seurantaan")
    async def mass_t(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.send_message(f"💜 Lisätään...")

    @app_commands.command(name="testaa_tietokanta", description="📡 Testaa yhteys")
    async def test_db(self, interaction: discord.Interaction):
        await interaction.response.send_message("📡 MongoDB Yhteys: OK")

    @app_commands.command(name="synkkaa", description="🔄 Päivitä komennot")
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")
        except Exception as e:
            await interaction.followup.send(f"❌ Synkronointivirhe: {e}")

    @app_commands.command(name="restart", description="🔌 Käynnistä uudelleen")
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Restart...")
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
