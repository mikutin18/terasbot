import discord
from discord import app_commands
from discord.ext import commands
import datetime

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tyhjenna", description="Poista haluttu määrä viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        """Poistaa viestejä ja estää 'Sovellus ei vastannut' -virheen."""
        await interaction.response.defer(ephemeral=True)
        
        if maara < 1 or maara > 100:
            return await interaction.followup.send("❌ Voit poistaa kerralla 1-100 viestiä.")

        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Siivottu {len(deleted)} viestiä kanavalta.")

    @app_commands.command(name="jaahy", description="Laita käyttäjä jäähylle (timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def jaahy(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int, syy: str = "Ei syytä"):
        await interaction.response.defer()
        
        # Tarkistetaan ettei yritetä moderoida ylempää roolia
        if kayttaja.top_role >= interaction.user.top_role:
            return await interaction.followup.send("❌ Et voi laittaa jäähylle henkilöä, jolla on sama tai korkeampi rooli kuin sinulla.")

        aika = datetime.timedelta(minutes=minuutit)
        try:
            await kayttaja.timeout(aika, reason=syy)
            embed = discord.Embed(
                title="🔇 Jäähy asetettu",
                description=f"**Käyttäjä:** {kayttaja.mention}\n**Kesto:** {minuutit} min\n**Syy:** {syy}",
                color=0xe67e22
            )
            await interaction.followup.send(embed=embed)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe jäähyn asettamisessa: {e}")

    @app_commands.command(name="porttikielto", description="Anna käyttäjälle bännit palvelimelta")
    @app_commands.checks.has_permissions(ban_members=True)
    async def porttikielto(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await interaction.response.defer()
        
        if kayttaja.top_role >= interaction.user.top_role:
            return await interaction.followup.send("❌ Sinulla ei ole valtuuksia bännätä tätä henkilöä.")
        
        try:
            await kayttaja.ban(reason=syy)
            await interaction.followup.send(f"🔨 **{kayttaja.display_name}** on saanut porttikiellon. Syy: {syy}")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe bännien antamisessa: {e}")

    @app_commands.command(name="potki", description="Potki käyttäjä palvelimelta")
    @app_commands.checks.has_permissions(kick_members=True)
    async def potki(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await interaction.response.defer()
        
        if kayttaja.top_role >= interaction.user.top_role:
            return await interaction.followup.send("❌ Sinulla ei ole valtuuksia potkia tätä henkilöä.")
        
        try:
            await kayttaja.kick(reason=syy)
            await interaction.followup.send(f"👢 **{kayttaja.display_name}** on potkittu palvelimelta. Syy: {syy}")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe potkimisessa: {e}")

    @app_commands.command(name="aseta_lokit", description="Aseta kanava, jonne moderointilokit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_lokit(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        """Tallentaa lokikanavan ID:n MongoDB:hen. Avain on sama kuin lokit.py:ssä."""
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Käytetään botin config_col -kokoelmaa, joka alustettiin main.py:ssä
            await self.bot.config_col.update_one(
                {"guild_id": interaction.guild.id},
                {"$set": {"modlog_channel_id": str(kanava.id)}},
                upsert=True
            )
            await interaction.followup.send(f"✅ Moderointilokit ohjattu kanavalle: {kanava.mention}")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe asetusten tallennuksessa: {e}")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
