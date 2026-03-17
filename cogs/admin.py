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
        embed = discord.Embed(title="🤖 TeräsBot Ohjekirja", color=0x2d55ff)
        embed.add_field(name="⚙️ Admin", value="`/synkkaa`, `/restart`, `/aseta_tervetuloa`, `/aseta_twitchkanava`, `/aseta_lokikanava`, `/testaa_tietokanta` ", inline=False)
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna`, `/jaahy`, `/potki`, `/banni`, `/unban` ", inline=False)
        embed.add_field(name="🎥 Striimit", value="`/twitch_lisaa`, `/twitch_poista`, `/twitch_lista` ", inline=False)
        embed.add_field(name="📩 Yhteisö", value="`/tikettipaneeli`, `/ehdota`, `/kysy` ", inline=False)
        embed.add_field(name="🎨 Viihde", value="`/vitsi`, `/noppa`, `/ennustus` ", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_tervetuloa", description="👋 Aseta tervetulokanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"welcome_channel": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"👋 Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava", description="🛡️ Aseta lokikanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_l_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"log_channel": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"🛡️ Lokikanava asetettu: {kanava.mention}")

    @app_commands.command(name="testaa_tietokanta", description="📡 Testaa tietokantayhteys")
    async def test_db(self, interaction: discord.Interaction):
        await interaction.response.defer()
        try:
            await self.bot.mongo_client.admin.command('ping')
            await interaction.followup.send("✅ MongoDB Yhteys: **KUNNOSSA**")
        except Exception as e:
            await interaction.followup.send(f"❌ MongoDB Yhteys: **VIRHE**\n`{e}`")

    @app_commands.command(name="synkkaa", description="🔄 Päivitä komennot")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...")
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
