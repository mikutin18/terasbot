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
        if self.bot.config_col is not None:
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
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # 4. PORTTIKIELTO (BAN)
    @app_commands.command(name="porttikielto", description="🔨 Anna käyttäjälle porttikielto")
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, kayttaja: discord.User, syy: str = "Ei syytä määritelty"):
        if kayttaja.id == interaction.user.id:
            return await interaction.response.send_message("❌ Et voi bännätä itseäsi.", ephemeral=True)
        
        try:
            await interaction.guild.ban(kayttaja, reason=syy)
            embed = discord.Embed(title="🔨 Porttikielto annettu", color=0xff0000)
            embed.add_field(name="Kohde", value=f"{kayttaja.name} ({kayttaja.id})")
            embed.add_field(name="Ylläpitäjä", value=interaction.user.name)
            embed.add_field(name="Syy", value=syy)
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # 5. PORTTIKIELLON POISTO (UNBAN)
    @app_commands.command(name="unban", description="🔓 Poista käyttäjän porttikielto")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str, syy: str = "Ei syytä määritelty"):
        try:
            user = await self.bot.fetch_user(int(kayttaja_id))
            await interaction.guild.unban(user, reason=syy)
            
            embed = discord.Embed(title="🔓 Porttikielto poistettu", color=0x2ecc71)
            embed.add_field(name="Kohde", value=f"{user.name} ({user.id})")
            embed.add_field(name="Ylläpitäjä", value=interaction.user.name)
            
            await interaction.response.send_message(embed=embed)
        except ValueError:
            await interaction.response.send_message("❌ ID:n on oltava numeroita.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: Käyttäjää ei löytynyt tai hänellä ei ole bännejä. `{e}`", ephemeral=True)

    # 6. POTKUT (KICK)
    @app_commands.command(name="potkut", description="👢 Potki käyttäjä palvelimelta")
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä määritelty"):
        try:
            await jasen.kick(reason=syy)
            embed = discord.Embed(title="👢 Käyttäjä potkittu", color=0xf1c40f)
            embed.add_field(name="Kohde", value=jasen.mention)
            embed.add_field(name="Ylläpitäjä", value=interaction.user.mention)
            embed.add_field(name="Syy", value=syy)
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # 7. BÄNNILISTA
    @app_commands.command(name="bannilista", description="📜 Näytä lista porttikiellon saaneista")
    @app_commands.checks.has_permissions(ban_members=True)
    async def banlist(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        bans = [entry async for entry in interaction.guild.bans(limit=10)]
        
        if not bans:
            return await interaction.followup.send("Palvelimella ei ole voimassa olevia porttikieltoja.")
        
        teksti = "\n".join([f"• **{b.user.name}** (ID: {b.user.id}) - Syy: {b.reason}" for b in bans])
        await interaction.followup.send(f"### Viimeisimmät porttikiellot:\n{teksti}")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
