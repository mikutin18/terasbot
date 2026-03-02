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
        """Näyttää kuvien mukaisen hallintapaneelin."""
        embed = discord.Embed(
            title="🤖 TeräsBot - Ohjekirja", 
            description="Tässä on listaus botin nykyisistä ominaisuuksista!\nKaikki komennot alkavat vinoviivalla `/` .",
            color=discord.Color.blue()
        )
        if self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)

        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna`, `/jaahy`, `/potki`", inline=False)
        embed.add_field(name="⚙️ Asetukset", value="`/aseta_tervetuloa`, `/aseta_jasenrooli`, `/synkkaa`", inline=False)
        embed.add_field(name="🎥 Striimit", value="`/twitch_lisaa`, `/kick_lisaa`, `/twitch_lista`", inline=False)
        embed.add_field(name="🛠️ Työkalut", value="`/testaa_tervetuloa`, `/restart`", inline=False)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="testaa_tervetuloa", description="🧪 Testaa tervetuloviestiä ja kuvaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        """Kutsuu welcome.py:n lähetysfunktiota manuaalisesti."""
        await interaction.response.send_message("🔄 Generoidaan testiä...", ephemeral=True)
        
        welcome_cog = self.bot.get_cog("Welcome")
        if welcome_cog:
            await welcome_cog.send_welcome_message(interaction.user)
        else:
            await interaction.followup.send("❌ Welcome-moduulia ei löytynyt.", ephemeral=True)

    @app_commands.command(name="synkkaa", description="🔄 Päivitä botin komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu {len(synced)} slash-komentoa!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
