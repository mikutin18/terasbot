import discord
from discord import app_commands
from discord.ext import commands
import datetime

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # 1. VIESTIEN TYHJENNYS
    @app_commands.command(name="tyhjenna", description="🗑️ Poista tietty määrä viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def clear(self, interaction: discord.Interaction, maara: int):
        if maara < 1 or maara > 100:
            return await interaction.response.send_message("❌ Voit poistaa kerrallaan 1-100 viestiä.", ephemeral=True)

        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Poistettu {len(deleted)} viestiä.")

    # 2. LOKIKANAVAN ASETTAMINEN (UUSI)
    @app_commands.command(name="aseta_lokit", description="🛠️ Aseta kanava, johon ylläpidon lokit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_logs(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if self.bot.db is not None:
            try:
                await self.bot.config_col.update_one(
                    {"guild_id": interaction.guild_id},
                    {"$set": {"log_channel_id": str(kanava.id)}},
                    upsert=True
                )
                
                embed = discord.Embed(
                    title="✅ Lokit käytössä",
                    description=f"Tästä lähtien viestien muokkaukset, poistot ja liittymiset lokitetaan kanavalle: {kanava.mention}",
                    color=0x2ecc71
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
            except Exception as e:
                await interaction.response.send_message(f"❌ Tietokantavirhe: {e}", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Tietokantayhteyttä ei ole alustettu.", ephemeral=True)

    # 3. JÄÄHY (TIMEOUT)
    @app_commands.command(name="jaahy", description="⏳ Aseta käyttäjä jäähylle")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, jasen: discord.Member, minuutit: int, syy: str = "Ei syytä määritelty"):
        if minuutit < 1:
            return await interaction.response.send_message("❌ Jäähyn on oltava vähintään 1 minuutti.", ephemeral=True)

        try:
            duration = datetime.timedelta(minutes=minuutit)
            await jasen.timeout(duration, reason=syy)
            
            embed = discord.Embed(
                title="⏳ Jäähy asetettu",
                description=f"Käyttäjä {jasen.mention} on asetettu jäähylle.",
                color=0xe67e22
            )
            embed.add_field(name="Kesto", value=f"{minuutit} minuuttia")
            embed.add_field(name="Syy", value=syy)
            
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe jäähyn asettamisessa: {e}", ephemeral=True)

    # 4. TERVETULOKANAVAN ASETTAMINEN
    @app_commands.command(name="aseta_tervetuloa", description="👋 Aseta kanava, jonne tervetuloviestit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if self.bot.db is not None:
            await self.bot.config_col.update_one(
                {"guild_id": interaction.guild_id},
                {"$set": {"welcome_channel_id": str(kanava.id)}},
                upsert=True
            )
            await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
