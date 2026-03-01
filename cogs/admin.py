import discord
from discord.ext import commands
from discord import app_commands
import sys
import os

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
        embed.add_field(name="🎥 Striimaus", value="`/twitch_lisaa` • `/kick_lisaa` • `/aseta_striimaajarooli` • `/poista`", inline=False)
        embed.add_field(name="⚙️ Admin & Setup", value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_tikettipiste` • `/aseta_ehdotuskanava` • `/aseta_kysymyskanava` • `/massaroolitus` • `/restart` • `/nollaa_botti`", inline=False)
        embed.add_field(name="🛠️ Ekstrat & Apu", value="`/kysely` • `/ehdota` • `/tikettipaneeli` • `/testaa_tervehdys` • `/testaa_tietokanta` • `/synkkaa`", inline=False)
        
        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="nollaa_botti", description="⚠️ POISTAA KAIKKI PALVELIMEN ASETUKSET")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa_botti(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            await self.bot.config_col.delete_one({"guild_id": interaction.guild.id})
            await interaction.followup.send("✅ Kaikki asetukset nollattu!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="restart", description="🔄 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        await self.bot.close()
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="synkkaa", description="🔄 Päivitä slash-komennot")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Päivitetty {len(synced)} komentoa!", ephemeral=True)

    @app_commands.command(name="testaa_tervehdys", description="🧪 Simuloi tervetuloviestiä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervehdys(self, interaction: discord.Interaction):
        welcome_cog = self.bot.get_cog("Welcome")
        if welcome_cog:
            await welcome_cog.send_welcome_message(interaction.user)
            await interaction.response.send_message("✅ Testi lähetetty!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Welcome-moduulia ei ladattu.", ephemeral=True)

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Tarkista MongoDB-yhteys")
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        await interaction.response.send_message(f"✅ DB OK! Asetuksia löytyi.", ephemeral=True)

    @app_commands.command(name="aseta_striimaajarooli", description="🎮 Aseta striimaaja-rooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaajarooli asetettu: {rooli.name}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
