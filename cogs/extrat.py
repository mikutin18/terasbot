import discord
from discord.ext import commands
from discord import app_commands
import datetime

class Extrat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testaa_tervehdys", description="👋 Testaa tervetuloviestiä nykyiselle käyttäjälle")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervehdys(self, interaction: discord.Interaction):
        welcome_cog = self.bot.get_cog('Welcome')
        if welcome_cog:
            # Kutsuu Welcome-cogin logiikkaa
            await welcome_cog.on_member_join(interaction.user)
            await interaction.response.send_message("✅ Testiviesti lähetetty tervetulokanavalle!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Welcome-moduulia ei ole ladattu.", ephemeral=True)

    @app_commands.command(name="kayttaja_info", description="👤 Näytä tiedot tietystä jäsenestä")
    @app_commands.describe(jasen="Jäsen, jonka tiedot haluat nähdä")
    async def user_info(self, interaction: discord.Interaction, jasen: discord.Member = None):
        jasen = jasen or interaction.user
        
        roles = [role.mention for role in jasen.roles[1:]] # Ohitetaan @everyone
        
        embed = discord.Embed(title=f"Käyttäjätiedot: {jasen.display_name}", color=jasen.color)
        embed.set_thumbnail(url=jasen.display_avatar.url)
        embed.add_field(name="ID", value=jasen.id, inline=True)
        embed.add_field(name="Liittyi Discordiin", value=discord.utils.format_dt(jasen.created_at, "D"), inline=True)
        embed.add_field(name="Liittyi palvelimelle", value=discord.utils.format_dt(jasen.joined_at, "D"), inline=True)
        embed.add_field(name=f"Roolit ({len(roles)})", value=" ".join(roles) if roles else "Ei rooleja", inline=False)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="palvelin_info", description="🏰 Näytä tietoja tästä palvelimesta")
    async def server_info(self, interaction: discord.Interaction):
        guild = interaction.guild
        
        embed = discord.Embed(title=f"Palvelimen tiedot: {guild.name}", color=discord.Color.blue())
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
            
        embed.add_field(name="Omistaja", value=guild.owner.mention, inline=True)
        embed.add_field(name="Jäseniä", value=guild.member_count, inline=True)
        embed.add_field(name="Luotu", value=discord.utils.format_dt(guild.created_at, "D"), inline=True)
        embed.add_field(name="Kanavat", value=f"💬 {len(guild.text_channels)} | 🔊 {len(guild.voice_channels)}", inline=True)
        embed.add_field(name="Roolit", value=len(guild.roles), inline=True)
        embed.add_field(name="Boostit", value=f"Taso {guild.premium_tier} ({guild.premium_subscription_count} boostia)", inline=True)

        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Extrat(bot))
