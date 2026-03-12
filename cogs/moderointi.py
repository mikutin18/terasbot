import discord
from discord import app_commands
from discord.ext import commands
import datetime

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tyhjenna", description="🧹 Poista viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    @app_commands.guild_only()
    async def tyhjenna(self, interaction: discord.Interaction, maara: app_commands.Range[int, 1, 100]):
        """Poistaa määritetyn määrän viestejä (max 100 kerrallaan)."""
        await interaction.response.defer(ephemeral=True)
        
        # Purge palauttaa listan poistetuista viesteistä
        deleted = await interaction.channel.purge(limit=maara)
        
        await interaction.followup.send(f"🧹 Poistettu {len(deleted)} viestiä.", ephemeral=True)

    @app_commands.command(name="jaahy", description="⏳ Aseta käyttäjä jäähylle (timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    @app_commands.guild_only()
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        """Asettaa jäsenen jäähylle tiettyksi ajaksi."""
        
        if kayttaja.top_role >= interaction.user.top_role:
            return await interaction.response.send_message("❌ Et voi antaa jäähyä henkilölle, jolla on sama tai korkeampi rooli.", ephemeral=True)
        
        if minuutit <= 0:
            return await interaction.response.send_message("❌ Jäähyajan on oltava vähintään 1 minuutti.", ephemeral=True)

        try:
            kesto = datetime.timedelta(minutes=minuutit)
            await kayttaja.timeout(kesto, reason=f"Moderattori: {interaction.user}")
            
            embed = discord.Embed(
                description=f"⏳ **{kayttaja.mention}** on asetettu jäähylle.\n**Kesto:** {minuutit} minuuttia.",
                color=0xe67e22
            )
            await interaction.response.send_message(embed=embed)
            
        except discord.Forbidden:
            await interaction.response.send_message("❌ Botilla ei ole oikeuksia antaa jäähyä tälle käyttäjälle.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="estä_käyttäjä", description="🚫 Estä käyttäjä käyttämästä bottia (Blacklist)")
    @app_commands.checks.has_permissions(administrator=True)
    async def blacklist_add(self, interaction: discord.Interaction, kayttaja: discord.User, syy: str = "Ei syytä"):
        """Lisää käyttäjän botin sisäiseen estolistaan."""
        if self.bot.db is None:
            return await interaction.response.send_message("❌ Tietokantayhteyttä ei ole alustettu.", ephemeral=True)

        await self.bot.db.blacklist.update_one(
            {"_id": kayttaja.id},
            {"$set": {
                "syy": syy, 
                "estaja": interaction.user.name,
                "pvm": datetime.datetime.utcnow()
            }},
            upsert=True
        )
        await interaction.response.send_message(f"🚫 **{kayttaja.name}** (ID: `{kayttaja.id}`) on nyt estetty botin käytöstä.")

    @app_commands.command(name="poista_esto", description="✅ Poista botin käyttökielto")
    @app_commands.checks.has_permissions(administrator=True)
    async def blacklist_remove(self, interaction: discord.Interaction, kayttaja_id: str):
        """Poistaa käyttäjän estolistalta ID:n perusteella."""
        if self.bot.db is None:
            return await interaction.response.send_message("❌ Tietokantayhteyttä ei ole alustettu.", ephemeral=True)

        try:
            id_val = int(kayttaja_id)
            result = await self.bot.db.blacklist.delete_one({"_id": id_val})
            
            if result.deleted_count > 0:
                await interaction.response.send_message(f"✅ Käyttäjän `{kayttaja_id}` esto on poistettu.")
            else:
                await interaction.response.send_message(f"⚠️ ID:tä `{kayttaja_id}` ei löytynyt estolistalta.", ephemeral=True)
        except ValueError:
            await interaction.response.send_message("❌ Anna kelvollinen numeerinen ID.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
