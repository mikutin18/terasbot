import discord
from discord.ext import commands
from discord import app_commands
import datetime
from typing import Optional

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # === TYHJENNYS ===
    @app_commands.command(name="tyhjenna", description="🧹 Siivoa kanavalta jopa 100 viestiä kerralla")
    @app_commands.checks.has_permissions(manage_messages=True)
    @app_commands.checks.bot_has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        if maara < 1 or maara > 100:
            return await interaction.response.send_message("❌ Määrän pitää olla 1-100 väliltä.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True) 
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Siivottu {len(deleted)} viestiä kanavalta!")

    # === JÄÄHY (TIMEOUT) ===
    @app_commands.command(name="jaahy", description="⏱️ Laita jäsen jäähylle (Timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    @app_commands.checks.bot_has_permissions(moderate_members=True)
    async def jaahy(self, interaction: discord.Interaction, jasen: discord.Member, minuutit: int, syy: str = "Ei syytä annettu"):
        if jasen.top_role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("❌ Roolini ei riitä tämän käyttäjän muokkaamiseen.", ephemeral=True)
        
        kesto = datetime.timedelta(minutes=minuutit)
        try:
            await jasen.timeout(kesto, reason=syy)
            await interaction.response.send_message(f"⏱️ **{jasen.mention}** laitettiin jäähylle {minuutit} minuutiksi.\n**Syy:** {syy}")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # === POTKUT (KICK) ===
    @app_commands.command(name="potki", description="👢 Anna jäsenelle kenkää palvelimelta")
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
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.checks.bot_has_permissions(ban_members=True)
    async def banni(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä annettu", poista_viestit_paivilta: int = 0):
        if jasen.top_role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("❌ En voi bännätä henkilöä, jolla on sama tai korkeampi rooli.", ephemeral=True)
        
        if poista_viestit_paivilta < 0 or poista_viestit_paivilta > 7:
            return await interaction.response.send_message("❌ Voit poistaa viestejä vain 0-7 päivän ajalta.", ephemeral=True)

        try:
            await jasen.ban(reason=syy, delete_message_seconds=poista_viestit_paivilta * 86400)
            await interaction.response.send_message(f"🔨 **{jasen.name}** sai bännit.\n**Syy:** {syy}")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    # === BANNIEN POISTO (UNBAN) ===
    @app_commands.command(name="unban", description="🔓 Poista käyttäjän porttikielto (käytä ID:tä tai nimeä#0000)")
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.checks.bot_has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja: str):
        # Unban vaatii hieman enemmän vaivaa, koska käyttäjä ei ole enää Member-objekti
        await interaction.response.defer()
        
        bannatut = [entry async for entry in interaction.guild.bans()]
        target = None

        # Etsitään käyttäjää listasta (ID tai nimi)
        for ban_entry in bannatut:
            u = ban_entry.user
            if kayttaja == str(u.id) or kayttaja.lower() == str(u).lower():
                target = u
                break
        
        if target:
            await interaction.guild.unban(target)
            await interaction.followup.send(f"🔓 Porttikielto poistettu käyttäjältä **{target.name}**.")
        else:
            await interaction.followup.send(f"❌ Käyttäjää `{kayttaja}` ei löytynyt bännättyjen listalta.")

    # === VIRHEIDEN KÄSITTELY ===
    @tyhjenna.error
    @jaahy.error
    @potki.error
    @banni.error
    @unban.error
    async def mod_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingPermissions):
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ Sinulla ei ole oikeuksia tähän komentoon!", ephemeral=True)
            else:
                await interaction.followup.send("❌ Sinulla ei ole oikeuksia tähän komentoon!", ephemeral=True)
        elif isinstance(error, app_commands.BotMissingPermissions):
            msg = "❌ Minulta puuttuu oikeudet suorittaa tämä toiminto!"
            if not interaction.response.is_done():
                await interaction.response.send_message(msg, ephemeral=True)
            else:
                await interaction.followup.send(msg, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
