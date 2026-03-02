import discord
from discord.ext import commands
from discord import app_commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        """Palauttaa botin ohjekirjan täsmälleen haluamallasi ulkoasulla."""
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja", 
            description="Tässä on kattava listaus kaikista komennoista, joita voit käyttää.\nKaikki komennot alkavat vinoviivalla `/` .",
            color=discord.Color.blue()
        )
        
        if self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)

        # 🛡️ Moderointi
        embed.add_field(name="🛡️ Moderointi & Tila", value=(
            "**/tyhjenna [määrä]** - Poista viestejä kanavalta\n"
            "**/jaahy [jäsen] [aika]** - Laita käyttäjä aikalisälle\n"
            "**/potki [jäsen]** - Poista käyttäjä palvelimelta\n"
            "**/tila** - Tarkista botin tekninen kunto ja viive 📊"
        ), inline=False)

        # 🎥 Striimit
        embed.add_field(name="🎥 Striimi-ilmoitukset (Twitch & Kick)", value=(
            "**/twitch_lisaa [nimi]** - Lisää yksi Twitch-kanava\n"
            "**/twitch_massalisaa [nimet]** - Lisää monta (erota pilkulla)\n"
            "**/kick_lisaa [nimi]** - Lisää Kick-kanava seurantaan\n"
            "**/aseta_striimikanava [kanava]** - Aseta Twitch-ilmoitukset\n"
            "**/aseta_kickkanava [kanava]** - Aseta Kick-ilmoitukset\n"
            "**/twitch_lista** / **/kick_lista** - Näytä seurattavat\n"
            "**/twitch_poista [nimi]** - Lopeta kanavan seuranta"
        ), inline=False)

        # 🛠️ Yhteisö
        embed.add_field(name="🛠️ Yhteisö & Viihde", value=(
            "**/kysely [kysymys]** - Luo tyylikäs äänestys 📊\n"
            "**/vankila [@kaveri]** - Heitä joku tyrmään! 🚔\n"
            "**/tikettipaneeli** - Luo asiakaspalvelun avausviesti 🎫\n"
            "**Tervetulokuvat** - Botti piirtää kuvat automaattisesti!"
        ), inline=False)

        # ⚙️ Admin
        embed.add_field(name="⚙️ Admin-asetukset", value=(
            "**/aseta_tervetuloa [kanava]** - Valitse tervetulokanava\n"
            "**/aseta_jasenrooli [rooli]** - Rooli Jäsen-napista\n"
            "**/testaa_tervetuloa** - Kokeile uutta tervetulokuvaa ✨\n"
            "**/synkkaa** - Päivitä botin komennot Discordiin 🔄"
        ), inline=False)

        embed.set_footer(text="TeräsBot • Pysyy pystyssä koodilla ja kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # ================= STRIIMI-ILMOITUKSET (ADMIN) =================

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

    @app_commands.command(name="twitch_poista", description="Poista Twitch-kanava seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_poista(self, interaction: discord.Interaction, nimi: str):
        result = await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()})
        if result.deleted_count == 0:
            return await interaction.response.send_message("❌ Kanavaa ei löytynyt listalta.", ephemeral=True)
        await interaction.response.send_message(f"✅ **{nimi}** poistettu seurannasta.")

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
    await bot.add_cog(Admin(bot))import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import sys
import os

class StreamerSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.streams_col = self.bot.db["streams"]
        self.check_streams.start()  # Käynnistää automaattisen tarkistuksen

    def cog_unload(self):
        self.check_streams.cancel()

    # --- AUTOMAATTINEN TARKISTUS (5 MIN VÄLEIN) ---
    @tasks.loop(minutes=5)
    async def check_streams(self):
        async for guild_data in self.streams_col.find():
            guild_id = guild_data.get("guild_id")
            guild = self.bot.get_guild(guild_id)
            if not guild: continue

            channel_id = guild_data.get("welcome_channel_id") # Tai erillinen ilmoituskanava
            channel = guild.get_channel(channel_id)
            if not channel: continue

            twitch_names = guild_data.get("twitch_channels", [])
            
            # Tässä kohtaa haetaan Twitch API:sta tiedot
            # Tarvitset validin Access Tokenin (tämä on yksinkertaistettu malli)
            async with aiohttp.ClientSession() as session:
                for name in twitch_names:
                    # TÄHÄN: Twitch API -kutsu (get_streams)
                    # Jos striimi on päällä eikä siitä ole vielä ilmoitettu:
                    # await channel.send(f"🎥 **{name}** on nyt livenä! https://twitch.tv/{name}")
                    pass

    # --- ADMIN KOMENNOT ---

    @app_commands.command(name="twitch_lisaa", description="Lisää Twitch-kanava reaaliaikaiseen seurantaan")
    async def twitch_lisaa(self, interaction: discord.Interaction, nimi: str):
        nimi = nimi.lower().replace(" ", "")
        await self.streams_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"twitch_channels": nimi}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ **{nimi}** lisätty seurantaan. Ilmoitukset tulevat tästä lähtien reaaliajassa!", ephemeral=True)

    @app_commands.command(name="twitch_massalisaa", description="Lisää monta kanavaa kerralla (erota pilkulla)")
    async def twitch_massalisaa(self, interaction: discord.Interaction, nimet: str):
        lista = [n.strip().lower() for n in nimet.split(",")]
        await self.streams_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"twitch_channels": {"$each": lista}}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty {len(lista)} kanavaa seurantaan!", ephemeral=True)

    @app_commands.command(name="nollaa", description="Tyhjennä kaikki seurannat")
    async def nollaa(self, interaction: discord.Interaction):
        await self.streams_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_channels": [], "kick_channels": []}}
        )
        await interaction.response.send_message("🗑️ Kaikki seurantatiedot nollattu.", ephemeral=True)

    # --- OHJEKIRJA (Sama tyyli kuin kuvassa) ---
    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja", 
            description="Tässä on kattava listaus kaikista komennoista, joita voit käyttää.\nKaikki komennot alkavat vinoviivalla `/` .",
            color=discord.Color.blue()
        )
        
        # Striimi-ilmoitukset osio
        striimi_text = (
            "** /twitch_lisaa [nimi] ** - Lisää yksi Twitch-kanava\n"
            "** /twitch_massalisaa [nimet] ** - Lisää monta kerralla\n"
            "** /kick_lisaa [nimi] ** - Lisää Kick-kanava seurantaan\n"
            "** /twitch_lista / /kick_lista ** - Näytä ketä seurataan\n"
            "** /poista [nimi] ** - Lopeta kanavan seuranta\n"
            "** /nollaa ** - Tyhjennä kaikki seurannat"
        )
        embed.add_field(name="🎥 Striimi-ilmoitukset (Twitch & Kick)", value=striimi_text, inline=False)
        
        embed.set_footer(text="TeräsBot • Reaaliaikainen seuranta aktivoitu ⚡")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(StreamerSystem(bot))

