import discord
from discord.ext import commands
from discord import app_commands
import datetime
import asyncio
from typing import Optional

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # === TYHJENNYS ===
    @app_commands.command(name="tyhjenna", description="🧹 Siivoa kanavalta jopa 100 viestiä kerralla")
    @app_commands.describe(maara="Poistettavien viestien määrä (1-100)")
    @app_commands.checks.has_permissions(manage_messages=True)
    @app_commands.checks.bot_has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        if maara < 1 or maara > 100:
            return await interaction.response.send_message("❌ Määrän pitää olla 1-100 väliltä.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True) 
        try:
            # Tarkistetaan, että viestit eivät ole yli 14 päivää vanhoja (Discordin API-rajoitus)
            def on_kaksi_viikkoa(m):
                return (discord.utils.utcnow() - m.created_at).days < 14

            deleted = await interaction.channel.purge(limit=maara, check=on_kaksi_viikkoa)
            await interaction.followup.send(f"✅ Siivottu {len(deleted)} viestiä kanavalta! (Yli 14 päivää vanhoja viestejä ei poistettu)")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe siivouksessa: {e}")

    # === JÄÄHY (TIMEOUT) ===
    @app_commands.command(name="jaahy", description="⏱️ Laita jäsen jäähylle (Timeout)")
    @app_commands.describe(jasen="Käyttäjä jolle annetaan jäähy", minuutit="Jäähyn kesto minuutteina", syy="Jäähyn syy")
    @app_commands.checks.has_permissions(moderate_members=True)
    @app_commands.checks.bot_has_permissions(moderate_members=True)
    async def jaahy(self, interaction: discord.Interaction, jasen: discord.Member, minuutit: int, syy: str = "Ei syytä annettu"):
        if jasen == interaction.user:
            return await interaction.response.send_message("❌ Et voi laittaa itseäsi jäähylle.", ephemeral=True)
        
        if minuutit > 40320:
            return await interaction.response.send_message("❌ Jäähy voi olla enintään 28 päivää (40320 minuuttia).", ephemeral=True)

        if jasen.top_role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("❌ Roolini ei riitä tämän käyttäjän muokkaamiseen. Siirrä roolini ylemmäs listassa!", ephemeral=True)
        
        kesto = datetime.timedelta(minutes=minuutit)
        try:
            await jasen.timeout(kesto, reason=syy)
            await interaction.response.send_message(f"⏱️ **{jasen.mention}** laitettiin jäähylle {minuutit} minuutiksi.\n**Syy:** {syy}")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # === POTKUT (KICK) ===
    @app_commands.command(name="potki", description="👢 Anna jäsenelle kenkää palvelimelta")
    @app_commands.describe(jasen="Käyttäjä joka potkitaan", syy="Potkujen syy")
    @app_commands.checks.has_permissions(kick_members=True)
    @app_commands.checks.bot_has_permissions(kick_members=True)
    async def potki(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä annettu"):
        if jasen.top_role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("❌ Roolini on liian matala tämän käyttäjän potkimiseen.", ephemeral=True)

        try:
            await jasen.kick(reason=syy)
            await interaction.response.send_message(f"👢 **{jasen.name}** potkittiin pihalle.\n**Syy:** {syy}")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # === BANNAUS (BAN) ===
    @app_commands.command(name="banni", description="🔨 Porttikielto palvelimelle")
    @app_commands.describe(jasen="Käyttäjä joka bännätään", syy="Bännien syy", poista_viestit_paivilta="0-7 päivää")
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.checks.bot_has_permissions(ban_members=True)
    async def banni(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä annettu", poista_viestit_paivilta: int = 0):
        if jasen.top_role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("❌ Hierarkiavirhe: Kohde on samalla tai ylemmällä tasolla kuin botti.", ephemeral=True)
        
        if not 0 <= poista_viestit_paivilta <= 7:
            return await interaction.response.send_message("❌ Viestien poisto vain 0-7 päivän väliltä.", ephemeral=True)

        try:
            await jasen.ban(reason=syy, delete_message_seconds=poista_viestit_paivilta * 86400)
            await interaction.response.send_message(f"🔨 **{jasen.name}** sai bännit.\n**Syy:** {syy}")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # === BANNIEN POISTO (UNBAN) ===
    @app_commands.command(name="unban", description="🔓 Poista porttikielto ID:llä")
    @app_commands.describe(kayttaja_id="Käyttäjän ID-numero (esim. 123456789)")
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.checks.bot_has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str):
        await interaction.response.defer()
        
        try:
            user_id = int(kayttaja_id)
            # Yritetään hakea käyttäjä bännilistalta
            try:
                ban_entry = await interaction.guild.fetch_ban(discord.Object(id=user_id))
                user = ban_entry.user
                await interaction.guild.unban(user)
                await interaction.followup.send(f"🔓 Porttikielto poistettu käyttäjältä **{user.name}**.")
            except discord.NotFound:
                await interaction.followup.send(f"❌ Käyttäjää ID:llä `{kayttaja_id}` ei löytynyt bännättyjen listalta.")
        except ValueError:
            await interaction.followup.send("❌ Annettu ID ei ole numero.")
        except Exception as e:
            await interaction.followup.send(f"❌ Tapahtui virhe: {e}")

    # === VIRHEIDEN KÄSITTELY ===
    @tyhjenna.error
    @jaahy.error
    @potki.error
    @banni.error
    @unban.error
    async def mod_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingPermissions):
            msg = "❌ Sinulla ei ole oikeuksia tähän komentoon!"
        elif isinstance(error, app_commands.BotMissingPermissions):
            msg = "❌ Minulta puuttuu oikeudet! Tarkista, että roolini on tarpeeksi korkealla roolilistassa (vähintään kohteiden yläpuolella)."
        else:
            msg = f"❌ Tapahtui odottamaton virhe: {error}"

        if not interaction.response.is_done():
            await interaction.response.send_message(msg, ephemeral=True)
        else:
            await interaction.followup.send(msg, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
