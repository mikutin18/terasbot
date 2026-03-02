import discord
from discord.ext import commands
from discord import app_commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- OHJEKIRJA (PALAUTETTU ALKUPERÄISEEN TILAAN) ---
    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja", 
            description="Tässä on kattava listaus kaikista komennoista, joita voit käyttää.\nKaikki komennot alkavat vinoviivalla `/` .",
            color=discord.Color.blue()
        )
        
        if self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)

        # 🛡️ Moderointi & Tila
        moderointi_text = (
            "** /tyhjenna [määrä] ** - Poista viestejä kanavalta\n"
            "** /jaahy [jäsen] [aika] ** - Laita käyttäjä aikalisälle\n"
            "** /potki [jäsen] ** - Poista käyttäjä palvelimelta\n"
            "** /tila ** - Tarkista botin tekninen kunto ja viive 📊"
        )
        embed.add_field(name="🛡️ Moderointi & Tila", value=moderointi_text, inline=False)

        # 🎥 Striimi-ilmoitukset (Twitch & Kick)
        striimi_text = (
            "** /twitch_lisaa [nimi] ** - Lisää yksi Twitch-kanava\n"
            "** /twitch_massalisaa [nimet] ** - Lisää monta kerralla\n"
            "** /kick_lisaa [nimi] ** - Lisää Kick-kanava seurantaan\n"
            "** /twitch_lista / /kick_lista ** - Näytä ketä seurataan\n"
            "** /poista [nimi] ** - Lopeta kanavan seuranta\n"
            "** /nollaa ** - Tyhjennä kaikki seurannat"
        )
        embed.add_field(name="🎥 Striimi-ilmoitukset (Twitch & Kick)", value=striimi_text, inline=False)

        # 🛠️ Yhteisö & Viihde
        yhteiso_text = (
            "** /kysely [kysymys] ** - Luo tyylikäs äänestys 📊\n"
            "** /vankila [@kaveri] ** - Heitä joku tyrmään! 🚔\n"
            "** /tikettipaneeli ** - Luo asiakaspalvelun avausviesti 🎫\n"
            "**Tervetulokuvat** - Botti piirtää kuvat automaattisesti!"
        )
        embed.add_field(name="🛠️ Yhteisö & Viihde", value=yhteiso_text, inline=False)

        # ⚙️ Admin-asetukset
        admin_text = (
            "** /aseta_tervetuloa [kanava] ** - Valitse tervetulokanava\n"
            "** /aseta_jasenrooli [rooli] ** - Rooli Jäsen-napista\n"
            "** /aseta_striimaajarooli [rooli] ** - Rooli Striimaaja-napista\n"
            "** /testaa_tervetuloa ** - Kokeile uutta tervetulokuvaa ✨"
        )
        embed.add_field(name="⚙️ Admin-asetukset", value=admin_text, inline=False)

        embed.set_footer(text="TeräsBot • Pysyy pystyssä koodilla ja kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # --- MODEROINTI & TILA KOMENNOT ---
    @app_commands.command(name="tyhjenna", description="Poista viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Poistettu {len(deleted)} viestiä.", ephemeral=True)

    @app_commands.command(name="tila", description="Tarkista botin tekninen kunto")
    async def tila(self, interaction: discord.Interaction):
        ping = round(self.bot.latency * 1000)
        await interaction.response.send_message(f"📊 **Botin tila:**\nViive: {ping}ms\nPalvelimia: {len(self.bot.guilds)}", ephemeral=True)

    @app_commands.command(name="vankila", description="Heitä joku tyrmään!")
    async def vankila(self, interaction: discord.Interaction, kaveri: discord.Member):
        await interaction.response.send_message(f"🚔 {interaction.user.mention} heitti käyttäjän {kaveri.mention} tyrmään! ⛓️")

    # --- STRIIMI-ILMOITUKSET (RUNKO) ---
    @app_commands.command(name="twitch_lisaa", description="Lisää Twitch-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_lisaa(self, interaction: discord.Interaction, nimi: str):
        # Tähän lisätään tietokantatallennus (MongoDB)
        await interaction.response.send_message(f"✅ Lisätty Twitch-kanava: **{nimi}**", ephemeral=True)

    @app_commands.command(name="kick_lisaa", description="Lisää Kick-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def kick_lisaa(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.send_message(f"✅ Lisätty Kick-kanava: **{nimi}**", ephemeral=True)

    @app_commands.command(name="nollaa", description="Tyhjennä kaikki seurannat")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await interaction.response.send_message("🗑️ Kaikki seurannat tyhjennetty.", ephemeral=True)

    # --- ADMIN-ASETUKSET ---
    @app_commands.command(name="aseta_tervetuloa", description="Mihin tervetuloviestit menevät")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="synkkaa", description="Synkronoi slash-komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")

    @app_commands.command(name="restart", description="Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
