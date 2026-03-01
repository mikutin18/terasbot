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

        # Modit
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna` • `/jaahy` • `/banni` • `/unban` • `/potki` • `/vankila`", inline=False)
        # Striimit
        embed.add_field(name="🎥 Striimaus", value="`/twitch_lisaa` • `/twitch_lista` • `/kick_lisaa` • `/kick_lista` • `/aseta_striimaajarooli` • `/poista`", inline=False)
        # Admin
        embed.add_field(name="⚙️ Admin & Setup", value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_tikettipiste` • `/aseta_ehdotuskanava` • `/aseta_kysymyskanava` • `/massaroolitus` • `/restart` • `/synkkaa`", inline=False)
        # Ekstrat
        embed.add_field(name="🛠️ Ekstrat & Apu", value="`/kysely` • `/kysy_nyt` • `/ehdota` • `/tikettipaneeli` • `/sulje_tiketti` • `/roolilista` • `/testaa_tervehdys` • `/testaa_tietokanta`", inline=False)
        
        embed.set_footer(text="TeräsBot • Pysyy hereillä puhtaalla kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="restart", description="🔄 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        await self.bot.close()
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="synkkaa", description="🔄 Synkronoi slash-komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu `{len(synced)}` komentoa!", ephemeral=True)

    @app_commands.command(name="aseta_striimaajarooli", description="🎮 Aseta striimaaja-rooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Rooli asetettu: {rooli.name}")

    @app_commands.command(name="aseta_tervetuloa", description="🖼️ Aseta tervetulokanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="🎭 Aseta jäsen-nappi rooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsenrooli asetettu: {rooli.name}")

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Tarkista MongoDB-yhteys")
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        try:
            config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
            count = len(config) if config else 0
            await interaction.response.send_message(f"✅ Tietokanta OK! Asetuksia: {count}", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="testaa_tervehdys", description="🧪 Testaa tervetuloa")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervehdys(self, interaction: discord.Interaction):
        welcome_cog = self.bot.get_cog("Welcome")
        if welcome_cog:
            await welcome_cog.send_welcome_message(interaction.user)
            await interaction.response.send_message("✅ Testi lähetetty!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Welcome-moduulia ei löytynyt.", ephemeral=True)

    @app_commands.command(name="massaroolitus", description="👥 Anna rooli kaikille")
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.send_message("⏳ Työskennellään...", ephemeral=True)
        count = 0
        for m in interaction.guild.members:
            if rooli not in m.roles and not m.bot:
                try:
                    await m.add_roles(rooli)
                    count += 1
                except: continue
        await interaction.followup.send(f"✅ Valmis! Annettu {count} jäsenelle.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
