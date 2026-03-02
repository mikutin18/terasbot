import discord
from discord.ext import commands
from discord import app_commands
import sys
import os
import time
import datetime

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        """Palauttaa botin ohjekirjan."""
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja", 
            description="Tässä on kattava listaus kaikista komennoista.\nKaikki komennot alkavat vinoviivalla `/` .",
            color=discord.Color.blue()
        )
        
        if self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)

        # 🛡️ Moderointi
        embed.add_field(name="🛡️ Moderointi & Tila", value=(
            "**/tyhjenna [määrä]** - Poista viestejä kanavalta\n"
            "**/jaahy [jäsen] [minuutit]** - Laita käyttäjä aikalisälle\n"
            "**/potki [jäsen]** - Poista käyttäjä palvelimelta\n"
            "**/tila** - Tarkista botin tekninen kunto ja viive 📊"
        ), inline=False)

        # 🎥 Striimit
        embed.add_field(name="🎥 Striimi-ilmoitukset (Twitch & Kick)", value=(
            "**/twitch_lisaa [nimi]** - Lisää Twitch-kanava seurantaan\n"
            "**/kick_lisaa [nimi]** - Lisää Kick-kanava seurantaan\n"
            "**/aseta_striimikanava [kanava]** - Aseta Twitch-ilmoituskanava\n"
            "**/aseta_kickkanava [kanava]** - Aseta Kick-ilmoituskanava\n"
            "**/twitch_lista** / **/kick_lista** - Näytä seurattavat\n"
            "**/twitch_poista [nimi]** - Lopeta seuranta"
        ), inline=False)

        # 🛠️ Yhteisö & Admin
        embed.add_field(name="⚙️ Admin & Järjestelmä", value=(
            "**/synkkaa** - Päivitä komennot Discordiin 🔄\n"
            "**/aseta_tervetuloa [kanava]** - Valitse tervetulokanava\n"
            "**/restart** - Käynnistä botti uudelleen 🔌"
        ), inline=False)

        embed.set_footer(text="TeräsBot • Pysyy pystyssä koodilla ja kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # ================= MODEROINTI =================

    @app_commands.command(name="tyhjenna", description="Poista haluamasi määrä viestejä")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        if maara < 1 or maara > 100:
            return await interaction.response.send_message("Määrän on oltava 1-100 väliltä.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Poistettu {len(deleted)} viestiä.", ephemeral=True)

    @app_commands.command(name="jaahy", description="Laita käyttäjä aikalisälle (timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def jaahy(self, interaction: discord.Interaction, jasen: discord.Member, minuutit: int):
        aika = datetime.timedelta(minutes=minuutit)
        try:
            await jasen.timeout(aika)
            await interaction.response.send_message(f"✅ {jasen.mention} asetettu jäähylle {minuutit} minuutiksi.")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="potki", description="Potki jäsen palvelimelta")
    @app_commands.checks.has_permissions(kick_members=True)
    async def potki(self, interaction: discord.Interaction, jasen: discord.Member, syy: str = "Ei syytä"):
        try:
            await jasen.kick(reason=syy)
            await interaction.response.send_message(f"✅ {jasen.display_name} potkittu. Syy: {syy}")
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="tila", description="Näytä botin tila ja viive")
    async def tila(self, interaction: discord.Interaction):
        viive = round(self.bot.latency * 1000)
        embed = discord.Embed(title="📊 Botin tila", color=discord.Color.green())
        embed.add_field(name="Viive (Latency)", value=f"📡 {viive}ms")
        embed.add_field(name="Palvelimet", value=f"🏠 {len(self.bot.guilds)}")
        await interaction.response.send_message(embed=embed)

    # ================= STRIIMI-ILMOITUKSET =================

    @app_commands.command(name="aseta_striimikanava", description="Valitse kanava Twitch-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimikanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.db.guild_settings.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Twitch-ilmoitukset ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="aseta_kickkanava", description="Valitse kanava Kick-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kickkanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.db.guild_settings.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kick_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kick-ilmoitukset ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="twitch_lisaa", description="Lisää Twitch-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_lisaa(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        twitch_cog = self.bot.get_cog("Twitch")
        users = await twitch_cog.hae_twitch_users([nimi])
        if not users:
            return await interaction.followup.send("❌ Kanavaa ei löytynyt Twitchistä.")
        
        u = users[0]
        await self.bot.twitch_col.update_one(
            {"guild_id": interaction.guild.id, "twitch_id": u["id"]},
            {"$set": {"guild_id": interaction.guild.id, "twitch_id": u["id"], "nimi": u["login"]}},
            upsert=True
        )
        await interaction.followup.send(f"✅ **{u['display_name']}** lisätty seurantaan!")

    @app_commands.command(name="kick_lisaa", description="Lisää Kick-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def kick_lisaa(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        kick_cog = self.bot.get_cog("Kick")
        data = await kick_cog.hae_kick_tiedot(nimi)
        if not data:
            return await interaction.followup.send("❌ Kick-kanavaa ei löytynyt.")

        username = data['user']['username']
        await self.bot.db.kick_col.update_one(
            {"guild_id": interaction.guild.id, "nimi": username.lower()},
            {"$set": {"guild_id": interaction.guild.id, "nimi": username.lower(), "nayttönimi": username}},
            upsert=True
        )
        await interaction.followup.send(f"✅ **{username}** lisätty Kick-seurantaan!")

    # ================= JÄRJESTELMÄ =================

    @app_commands.command(name="synkkaa", description="🔄 Päivitä botin komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
