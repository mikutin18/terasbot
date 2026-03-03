import discord
from discord.ext import commands
from discord import app_commands
import sys
import os
import time
import asyncio

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin virallinen ohjekirja")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja", 
            description="Tässä on kattava listaus kaikista komennoista.\nKaikki komennot alkavat vinoviivalla `/`.",
            color=0x2d55ff
        )
        
        if self.bot.user and self.bot.user.display_avatar:
            embed.set_author(name="TeräsBot", icon_url=self.bot.user.display_avatar.url)
            embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        embed.add_field(name="🛡️ Moderointi & Tila", value=(
            "`/tyhjenna` - Siivoa kanava\n`/jaahy` - Timeout\n`/potki` - Kick\n`/banni` / `/unban` - Porttikielto\n`/tila` - Botin kunto"
        ), inline=False)

        embed.add_field(name="🎥 Striimit", value=(
            "`/twitch_lisaa` / `/kick_lisaa`\n`/twitch_lista` / `/kick_lista`\n`/poista` / `/nollaa`"
        ), inline=False)

        embed.add_field(name="🛠️ Yhteisö & Viihde", value=(
            "`/kysely` / `/ehdota`\n`/vankila` / `/wanted`\n`/tikettipaneeli` / `/kysy_nyt`"
        ), inline=False)

        embed.add_field(name="⚙️ Admin-asetukset", value=(
            "`/aseta_tervetuloa`\n`/aseta_jasenrooli`\n`/aseta_striimaajarooli`\n`/massaroolitus`\n`/restart` / `/synkkaa`"
        ), inline=False)

        embed.set_footer(text="TeräsBot • Pysyy pystyssä koodilla ja kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_tervetuloa", description="👋 Valitse kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"welcome_channel_id": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetuloviestit ohjattu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_jasenrooli", description="✨ Valitse rooli jonka Jäsen-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"member_role_id": str(rooli.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**", ephemeral=True)

    @app_commands.command(name="massaroolitus", description="👥 Anna rooli kaikille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.send_message(f"⏳ Aloitetaan massaroolitus: **{rooli.name}**...", ephemeral=True)
        muokatut = 0
        for member in interaction.guild.members:
            if rooli not in member.roles and not member.bot:
                try:
                    await member.add_roles(rooli)
                    muokatut += 1
                    await asyncio.sleep(0.4)
                except: continue
        await interaction.followup.send(f"✅ Valmis! Annettu {muokatut} jäsenelle.", ephemeral=True)

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Testaa yhteys tietokantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tietokanta(self, interaction: discord.Interaction):
        start = time.perf_counter()
        await self.bot.db_client.admin.command('ping')
        end = time.perf_counter()
        await interaction.response.send_message(f"✅ Tietokanta OK! Viive: {(end - start) * 1000:.2f}ms")

    @app_commands.command(name="synkkaa", description="🔄 Pakota komentojen päivitys")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
