import discord
from discord.ext import commands
from discord import app_commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def get_twitch_cog(self):
        """Hakee Twitch-cogin, jotta voimme käyttää sen metodeja muista moduuleista."""
        return self.bot.get_cog("Twitch")

    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja",
            description="Tässä on kattava listaus komennoista. Kaikki komennot alkavat `/`.",
            color=discord.Color.blue()
        )
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna` • `/jaahy` • `/potki` • `/banni` • `/unban`", inline=False)
        embed.add_field(name="🎥 Twitch-seuranta", value="`/twitch_lisaa` • `/twitch_massalisaa` • `/twitch_lista` • `/poista` • `/nollaa`", inline=False)
        embed.add_field(name="⚙️ Asetukset", value="`/aseta_kanava` • `/aseta_tervetuloa` • `/rooli_seurantaan`", inline=False)
        embed.add_field(name="📊 Muuta", value="`/tila` • `/ping` • `/kysely` • `/tiketti`", inline=False)
        embed.set_footer(text="TeräsBot ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tila", description="📊 Botin tila ja seurannat")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # Lasketaan seurattavat kanavat tietokannasta
        t_m = await self.bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
        
        embed = discord.Embed(title="📊 Palvelimen tila", color=discord.Color.green())
        embed.add_field(name="Seurannat", value=f"Twitch-kanavia: `{t_m}`", inline=True)
        embed.add_field(name="Viive (Ping)", value=f"`{round(self.bot.latency * 1000)}ms`", inline=True)
        
        # Haetaan asetetut kanavat konfiguraatiosta
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id}) or {}
        ann_chan = f"<#{conf.get('channel_id')}>" if conf.get('channel_id') else "Ei asetettu"
        wel_chan = f"<#{conf.get('welcome_channel_id')}>" if conf.get('welcome_channel_id') else "Ei asetettu"
        
        embed.add_field(name="Ilmoituskanava", value=ann_chan, inline=False)
        embed.add_field(name="Tervetulokanava", value=wel_chan, inline=False)
        
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Lisää koko roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        
        twitch_cog = self.get_twitch_cog()
        if not twitch_cog:
            return await interaction.followup.send("❌ Twitch-moduuli ei ole ladattu tai se on rikki.")

        # Kerätään nimet listaan (max 100 nimeä kerralla Twitch API -rajoitusten vuoksi)
        nimet = [m.name for m in rooli.members if not m.bot][:100]
        if not nimet:
            return await interaction.followup.send("⚠️ Roolissa ei ole ihmisjäseniä lisättäväksi.")

        # Käytetään Twitch-cogin valmista massahakua
        found_users = await twitch_cog.hae_twitch_users(nimet)
        lisatty = 0

        for u in found_users:
            await self.bot.twitch_col.update_one(
                {"guild_id": interaction.guild.id, "twitch_id": u["id"]},
                {"$set": {"nimi": u["login"], "guild_id": interaction.guild.id}},
                upsert=True
            )
            # Tilataan EventSub-ilmoitukset reaaliajassa
            await twitch_cog.tilaa_striimi_tapahtumat(u["id"])
            lisatty += 1

        await interaction.followup.send(f"✅ Lisätty **{lisatty}** jäsentä seurantaan roolista {rooli.name}.")

    @app_commands.command(name="aseta_kanava", description="Aseta kanava johon striimi-ilmoitukset tulevat")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"channel_id": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimi-ilmoitukset ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="aseta_tervetuloa", description="Aseta kanava uusille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"welcome_channel_id": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetuloviestit ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="poista", description="Poista Twitch-kanava seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()})
        await interaction.response.send_message(f"🗑️ Poistettu seurannasta: **{nimi}**")

    @app_commands.command(name="nollaa", description="Tyhjennä koko palvelimen Twitch-seurantalista")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ Kaikki tämän palvelimen Twitch-seurannat on poistettu.")

async def setup(bot):
    await bot.add_cog(Admin(bot))import discord
from discord.ext import commands
from discord import app_commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def get_twitch_cog(self):
        """Hakee Twitch-cogin, jotta voimme käyttää sen metodeja."""
        return self.bot.get_cog("Twitch")

    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja",
            description="Tässä on kattava listaus komennoista. Kaikki komennot alkavat `/`.",
            color=discord.Color.blue()
        )
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna` • `/jaahy` • `/potki` • `/banni` • `/unban`", inline=False)
        embed.add_field(name="🎥 Twitch-seuranta", value="`/twitch_lisaa` • `/twitch_massalisaa` • `/twitch_lista` • `/poista` • `/nollaa`", inline=False)
        embed.add_field(name="⚙️ Asetukset", value="`/aseta_kanava` • `/aseta_tervetuloa` • `/rooli_seurantaan`", inline=False)
        embed.add_field(name="📊 Muuta", value="`/tila` • `/ping`", inline=False)
        embed.set_footer(text="TeräsBot ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tila", description="📊 Botin tila ja seurannat")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        t_m = await self.bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
        
        embed = discord.Embed(title="📊 Palvelimen tila", color=discord.Color.green())
        embed.add_field(name="Seurannat", value=f"Twitch-kanavia: `{t_m}`", inline=True)
        embed.add_field(name="Viive (Ping)", value=f"`{round(self.bot.latency * 1000)}ms`", inline=True)
        
        # Haetaan asetetut kanavat
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id}) or {}
        ann_chan = f"<#{conf.get('channel_id')}>" if conf.get('channel_id') else "Ei asetettu"
        wel_chan = f"<#{conf.get('welcome_channel_id')}>" if conf.get('welcome_channel_id') else "Ei asetettu"
        
        embed.add_field(name="Ilmoituskanava", value=ann_chan, inline=False)
        embed.add_field(name="Tervetulokanava", value=wel_chan, inline=False)
        
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Lisää koko roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        
        twitch_cog = self.get_twitch_cog()
        if not twitch_cog:
            return await interaction.followup.send("❌ Twitch-moduuli ei ole ladattu.")

        # Kerätään kaikkien jäsenten nimet (max 100 kerralla Twitchin rajoituksen takia)
        nimet = [m.name for m in rooli.members if not m.bot][:100]
        if not nimet:
            return await interaction.followup.send("⚠️ Roolissa ei ole ihmisjäseniä.")

        found_users = await twitch_cog.hae_twitch_users(nimet)
        lisatty = 0

        for u in found_users:
            await self.bot.twitch_col.update_one(
                {"guild_id": interaction.guild.id, "twitch_id": u["id"]},
                {"$set": {"nimi": u["login"], "guild_id": interaction.guild.id}},
                upsert=True
            )
            await twitch_cog.tilaa_striimi_tapahtumat(u["id"])
            lisatty += 1

        await interaction.followup.send(f"✅ Lisätty **{lisatty}** jäsentä seurantaan roolista {rooli.name}.")

    @app_commands.command(name="aseta_kanava", description="Aseta kanava johon striimi-ilmoitukset tulevat")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        # Käytetään 'channel_id' jotta se täsmää Twitch-cogin kanssa
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"channel_id": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimi-ilmoitukset lähetetään nyt kanavalle: {kanava.mention}")

    @app_commands.command(name="aseta_tervetuloa", description="Aseta kanava uusille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"welcome_channel_id": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetuloviestit lähetetään nyt kanavalle: {kanava.mention}")

    @app_commands.command(name="poista", description="Poista Twitch-kanava seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()})
        await interaction.response.send_message(f"🗑️ Poistettu seurannasta: **{nimi}**")

    @app_commands.command(name="nollaa", description="Tyhjennä koko palvelimen Twitch-seurantalista")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ **Kaikki** tämän palvelimen Twitch-seurannat on nyt nollattu.")

async def setup(bot):
    await bot.add_cog(Admin(bot))import discord
from discord.ext import commands
from discord import app_commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_twitch_user_id(self, nickname):
        """Hakee numeerisen ID:n Twitch-nimen perusteella."""
        if not self.bot.twitch_token: 
            await self.bot.get_twitch_token()
        
        headers = {
            "Client-ID": os.getenv("TWITCH_ID"),
            "Authorization": f"Bearer {self.bot.twitch_token}"
        }
        url = f"https://api.twitch.tv/helix/users?login={nickname}"
        async with self.bot.session.get(url, headers=headers) as resp:
            data = await resp.json()
            if data.get("data") and len(data["data"]) > 0:
                return data["data"][0]["id"]
        return None

    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja",
            description="Tässä on kattava listaus komennoista. Kaikki komennot alkavat `/`.",
            color=discord.Color.blue()
        )
        embed.add_field(name="🛡️ Moderointi & Tila", value="`/tyhjenna` • `/jaahy` • `/potki` • `/tila` 📊", inline=False)
        embed.add_field(name="🎥 Striimi-ilmoitukset", value="`/twitch_lisaa` • `/rooli_seurantaan` 🚀 • `/poista` • `/nollaa`", inline=False)
        embed.add_field(name="⚙️ Admin-asetukset", value="`/aseta_tervetuloa` • `/aseta_kanava` • `/aseta_jasenrooli` • `/massaroolitus` ⚡", inline=False)
        embed.add_field(name="🛠️ Ekstrat & Viihde", value="`/kysely` • `/vankila` • `/tikettipaneeli` • `/roolilista` ✅", inline=False)
        embed.set_footer(text="TeräsBot ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tila", description="📊 Botin tila ja seurannat")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        t_m = await self.bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
        embed = discord.Embed(title="📊 Tilastot", color=discord.Color.green())
        embed.add_field(name="Seurannat", value=f"Twitch: `{t_m}`", inline=True)
        embed.add_field(name="⚡ Ping", value=f"`{round(self.bot.latency * 1000)}ms`", inline=True)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="twitch_lisaa", description="Lisää Twitch-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_lisaa(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer(ephemeral=True)
        user_id = await self.get_twitch_user_id(nimi.lower())
        if user_id:
            await self.bot.twitch_col.update_one(
                {"guild_id": interaction.guild.id, "twitch_id": user_id},
                {"$set": {"nimi": nimi.lower(), "lisatty_by": interaction.user.name}},
                upsert=True
            )
            await self.bot.subscribe_twitch(user_id)
            await interaction.followup.send(f"✅ Lisätty: **{nimi}**")
        else:
            await interaction.followup.send(f"❌ Käyttäjää **{nimi}** ei löytynyt.")

    @app_commands.command(name="rooli_seurantaan", description="Lisää roolin jäsenet seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        lisatty = 0
        for member in rooli.members:
            if member.bot: continue
            user_id = await self.get_twitch_user_id(member.name.lower())
            if user_id:
                await self.bot.twitch_col.update_one(
                    {"guild_id": interaction.guild.id, "twitch_id": user_id},
                    {"$set": {"nimi": member.name.lower()}}, upsert=True
                )
                await self.bot.subscribe_twitch(user_id)
                lisatty += 1
        await interaction.followup.send(f"✅ Lisätty {lisatty} jäsentä roolista {rooli.name}.")

    @app_commands.command(name="aseta_kanava", description="Aseta ilmoituskanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"announcement_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_tervetuloa", description="Aseta tervetulokanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava: {kanava.mention}")

    @app_commands.command(name="poista", description="Poista seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()})
        await interaction.response.send_message(f"🗑️ Poistettu: {nimi}")

    @app_commands.command(name="nollaa", description="Nollaa seurannat")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ Kaikki seurannat nollattu.")

async def setup(bot):
    await bot.add_cog(Admin(bot))


