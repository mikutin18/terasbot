import discord
from discord.ext import commands
from discord import app_commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Ohjekirja", 
            description="Tässä on listaus botin nykyisistä ominaisuuksista ja komennoista!\nKaikki komennot aloitetaan vinoviivalla `/` .",
            color=discord.Color.blue()
        )
        embed.add_field(name="🛡️ Moderointi (Ylläpito)", value="`/tyhjenna` • `/jaahy` • `/banni` • `/unban` • `/potki` • `/vankila`", inline=False)
        embed.add_field(name="⚙️ Asetukset (Admin)", value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_striimaajarooli` • `/aseta_tikettipiste` • `/aseta_ehdotuskanava` • `/aseta_kysymyskanava` • `/massaroolitus` • `/restart` • `/nollaa_botti`", inline=False)
        embed.add_field(name="🎥 Striimi-ilmoitukset", value="`/twitch_lisaa` • `/kick_lisaa` • `/poista` • `/nollaa`", inline=False)
        embed.add_field(name="🛠️ Yhteisö & Työkalut", value="`/kysely` • `/ehdota` • `/tikettipaneeli` • `/testaa_tervehdys` • `/testaa_tietokanta` • `/synkkaa`", inline=False)
        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # --- ADMIN SETTINGS ---

    @app_commands.command(name="aseta_tervetuloa", description="Mihin tervetuloviestit menevät")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_jasenrooli", description="Rooli jonka Jäsen-nappi tai liittyminen antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"auto_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsenrooli asetettu: **{rooli.name}**", ephemeral=True)

    @app_commands.command(name="aseta_striimaajarooli", description="Rooli joka annetaan striimaajille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaajarooli asetettu: **{rooli.name}**", ephemeral=True)

    @app_commands.command(name="aseta_tikettipiste", description="Aseta kanava johon tikettipaneeli luodaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tikettipiste(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"ticket_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tikettipiste asetettu kanavalle: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_ehdotuskanava", description="Kanava jonne ehdotukset menevät")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_ehdotuskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"suggestion_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ehdotuskanava asetettu: {kanava.mention}", ephemeral=True)

    # --- TOOLS & TESTING ---

    @app_commands.command(name="restart", description="Käynnistää botin uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        # Tämä sulkee botin. Jos käytät PM2 tai vastaavaa, se käynnistää botin heti takaisin.
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="testaa_tervehdys", description="Testaa tervetuloviestin ulkoasua")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervehdys(self, interaction: discord.Interaction):
        # Simuloidaan tervetuloa-embed
        embed = discord.Embed(title=f"Tervetuloa palvelimelle!", description=f"Kiva nähdä sinut täällä, {interaction.user.mention}!", color=discord.Color.green())
        embed.set_thumbnail(url=interaction.user.display_avatar.url)
        await interaction.response.send_message("Tältä tervetuloviesti näyttää:", embed=embed, ephemeral=True)

    @app_commands.command(name="massaroolitus", description="Lisää rooli kaikille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        count = 0
        async for member in interaction.guild.fetch_members(limit=None):
            if not member.bot and rooli not in member.roles:
                try:
                    await member.add_roles(rooli)
                    count += 1
                except: continue
        await interaction.followup.send(f"⚡ Roolitettu {count} jäsentä!")

    @app_commands.command(name="synkkaa", description="Synkronoi slash-komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")

async def setup(bot):
    await bot.add_cog(Admin(bot))
