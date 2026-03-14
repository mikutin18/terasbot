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

    # 2. LOKIKANAVAN ASETTAMINEN
    @app_commands.command(name="aseta_lokit", description="🛠️ Aseta kanava, johon ylläpidon lokit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_logs(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if self.bot.db is not None:
            try:
                await self.bot.config_col.update_one(
                    {"guild_id": interaction.guild_id},
                    {"$set": {"log_channel_id": kanava.id}},
                    upsert=True
                )
                
                embed = discord.Embed(
                    title="✅ Lokit käytössä",
                    description=f"Tästä lähtien moderointitoiminnot lokitetaan kanavalle: {kanava.mention}",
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
            
            # Automaattinen lokitus, jos lokikanava on asetettu
            config = await self.bot.config_col.find_one({"guild_id": interaction.guild_id})
            if config and "log_channel_id" in config:
                log_chan = interaction.guild.get_channel(config["log_channel_id"])
                if log_chan:
                    log_embed = discord.Embed(title="Log: Jäähy", color=0xff0000)
                    log_embed.add_field(name="Kohde", value=jasen.mention)
                    log_embed.add_field(name="Ylläpitäjä", value=interaction.user.mention)
                    log_embed.add_field(name="Kesto", value=f"{minuutit} min")
                    log_embed.add_field(name="Syy", value=syy)
                    await log_chan.send(embed=log_embed)

        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe jäähyn asettamisessa: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
