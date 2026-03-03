import discord
from discord.ext import commands
from discord import app_commands
import datetime
import asyncio
from typing import Optional

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # === TYHJERNNYS ===
    @app_commands.command(name="tyhjenna", description="🧹 Siivoa kanavalta viestejä")
    @app_commands.describe(maara="Poistettavien viestien määrä (1-100)")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        if maara < 1 or maara > 100:
            return await interaction.response.send_message("❌ Määrän pitää olla 1-100 väliltä.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True) 
        try:
            # Tarkistetaan, että viestit eivät ole yli 14 päivää vanhoja
            def on_kaksi_viikkoa(m):
                return (discord.utils.utcnow() - m.created_at).days < 14

            deleted = await interaction.channel.purge(limit=maara, check=on_kaksi_viikkoa)
            await interaction.followup.send(f"✅ Siivottu {len(deleted)} viestiä! (Discordin rajoitusten vuoksi yli 14pv vanhoja viestejä ei poistettu)")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe siivouksessa: {e}")

    # === JÄÄHY (TIMEOUT) ===
    @app_commands.command(name="jaahy", description="⏱️ Laita jäsen jäähylle (Timeout)")
    @app_commands.describe(jasen="Käyttäjä jolle annetaan jäähy", minuutit="Jäähyn kesto minuutteina", syy="Jäähyn syy")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def jaahy(self, interaction: discord.Interaction, jasen: discord.Member, minuutit: int, syy: str = "Ei syytä annettu"):
        if jasen.id == interaction.user.id:
            return await interaction.response.send_message("❌ Et voi laittaa itseäsi jäähylle.", ephemeral=True)
        
        if jasen.top_role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("❌ Roolini ei riitä tämän käyttäjän muokkaamiseen.", ephemeral=True)
        
        kesto = datetime.timedelta(minutes=minuutit)
        try:
            # Yritetään lähettää DM
            try:
                await jasen.send(f"⏱️ Sinut on laitettu jäähylle palvelimella **{interaction.guild.name}**.\n**Kesto:** {minuutit}min\n**Syy:** {syy}")
            except: pass

            await jasen.timeout(kesto, reason=f"Moderaattori: {interaction.user} | Syy: {syy}")
            await interaction.response.send_message(f"⏱️ **{jasen.mention}** laitettiin jäähylle {minuutit} minuutiksi.\n**Syy:** {syy}")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # === POTKUT (KICK) ===
    @app_commands.command(name="potki", description="👢 Anna jäsenelle kenkää palvelimelta")
    @app_commands.describe(jasen="Käyttäjä joka potkitaan", syy="Potkujen syy")
    @app_commands.checks.has_permissions(kick_members=True)
    async def potki(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä annettu"):
        if jasen.top_role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("❌ Roolini on liian matala tämän käyttäjän potkimiseen.", ephemeral=True)

        try:
            try:
                await jasen.send(f"👢 Sinut on potkittu palvelimelta **{interaction.guild.name}**.\n**Syy:** {syy}")
            except: pass

            await jasen.kick(reason=f"Moderaattori: {interaction.user} | Syy: {syy}")
            await interaction.response.send_message(f"👢 **{jasen.name}** potkittiin pihalle.\n**Syy:** {syy}")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # === BANNAUS (BAN) ===
    @app_commands.command(name="banni", description="🔨 Porttikielto palvelimelle")
    @app_commands.describe(jasen="Käyttäjä joka bännätään", syy="Bännien syy", viestien_poisto="Poistetaanko viestit (0-7 päivää)")
    @app_commands.checks.has_permissions(ban_members=True)
    async def banni(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä annettu", viestien_poisto: int = 0):
        if jasen.top_role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("❌ Hierarkiavirhe: Kohde on samalla tai ylemmällä tasolla kuin botti.", ephemeral=True)

        try:
            try:
                await jasen.send(f"🔨 Sait porttikiellon palvelimelle **{interaction.guild.name}**.\n**Syy:** {syy}")
            except: pass

            await jasen.ban(reason=f"Moderaattori: {interaction.user} | Syy: {syy}", delete_message_seconds=viestien_poisto * 86400)
            await interaction.response.send_message(f"🔨 **{jasen.name}** sai bännit.\n**Syy:** {syy}")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # === BANNIEN POISTO (UNBAN) ===
    @app_commands.command(name="unban", description="🔓 Poista porttikielto ID:llä")
    @app_commands.describe(id="Käyttäjän ID-numero")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, id: str):
        await interaction.response.defer()
        try:
            user = await self.bot.fetch_user(int(id))
            await interaction.guild.unban(user)
            await interaction.followup.send(f"🔓 Porttikielto poistettu käyttäjältä **{user.name}**.")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe porttikiellon poistossa: {e}")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
