
import discord
from discord import app_commands
from discord.ext import commands
import datetime

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- VIESTIEN POISTO ---
    @app_commands.command(name="tyhjenna", description="🧹 Poista tietty määrä viestejä")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def clear(self, interaction: discord.Interaction, maara: int):
        if maara < 1 or maara > 100:
            return await interaction.response.send_message("❌ Voit poistaa 1-100 viestiä kerrallaan.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Poistettu {len(deleted)} viestiä.", ephemeral=True)

    # --- BANNI JA POTKUT (OIKEASTI TOIMIVAT) ---
    @app_commands.command(name="banni", description="🚫 Anna porttikielto jäsenelle")
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä"):
        if jasen.top_role >= interaction.user.top_role:
            return await interaction.response.send_message("❌ Et voi bännätä henkilöä, jolla on sama tai korkeampi rooli!", ephemeral=True)
        
        await jasen.ban(reason=syy)
        embed = discord.Embed(title="🚫 Porttikielto annettu", color=0xff0000)
        embed.add_field(name="Kohde", value=jasen.mention, inline=True)
        embed.add_field(name="Ylläpitäjä", value=interaction.user.mention, inline=True)
        embed.add_field(name="Syy", value=syy, inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="potki", description="👢 Potki jäsen palvelimelta")
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä"):
        if jasen.top_role >= interaction.user.top_role:
            return await interaction.response.send_message("❌ Et voi potkia tätä henkilöä!", ephemeral=True)
        
        await jasen.kick(reason=syy)
        await interaction.response.send_message(f"👢 **{jasen.display_name}** on potkittu. Syy: {syy}")

    # --- JÄÄHY (TIMEOUT) ---
    @app_commands.command(name="jaahy", description="⏳ Laita jäsen jäähylle (timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, jasen: discord.Member, minuutit: int, syy: str = "Ei syytä"):
        if jasen.top_role >= interaction.user.top_role:
            return await interaction.response.send_message("❌ Et voi antaa jäähryä tälle henkilölle!", ephemeral=True)
        
        aika = datetime.timedelta(minutes=minuutit)
        await jasen.timeout(aika, reason=syy)
        await interaction.response.send_message(f"⏳ {jasen.mention} on asetettu jäähylle {minuutit} minuutiksi. Syy: {syy}")

    # --- VIIHDE/ROOLIPELI-MODEROINTI (Pidetään nämä hauskuutena) ---
    @app_commands.command(name="vankila", description="🔒 Laita joku leikkivankilaan")
    async def jail(self, interaction: discord.Interaction, kohde: discord.Member):
        await interaction.response.send_message(f"🔒 **{interaction.user.display_name}** heitti jäsenen {kohde.mention} vankilaan! ⛓️")

    @app_commands.command(name="wanted", description="🤠 Etsintäkuuluta jäsen")
    async def wanted(self, interaction: discord.Interaction, kohde: discord.Member):
        await interaction.response.send_message(f"🤠 **ETSINTÄKUULUTETTU!** {kohde.mention} on lainsuojaton! Palkkio: 1000€")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
