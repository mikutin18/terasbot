import discord
from discord.ext import commands
from discord import app_commands
import os
import datetime
import asyncio

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_twitch_user_id(self, nickname):
        """Hakee numeerisen ID:n Twitch-nimen perusteella."""
        if not self.bot.twitch_token: await self.bot.get_twitch_token()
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

    # --- TÄYDELLINEN OHJEKIRJA ---
    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja",
            description="Tässä on kattava listaus kaikista komennoista, joita voit käyttää. Kaikki komennot alkavat vinoviivalla `/`.",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="🛡️ Moderointi & Tila",
            value=(
                "`/tyhjenna [määrä]` - Poista viestejä kanavalta\n"
                "`/jaahy [jäsen] [aika]` - Laita käyttäjä aikalisälle\n"
                "`/potki [jäsen]` - Poista käyttäjä palvelimelta\n"
                "`/tila` - Tarkista ping ja seurantojen määrä 📊"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🎥 Striimi-ilmoitukset",
            value=(
                "`/twitch_lisaa [nimi]` - Lisää kanava seurantaan\n"
                "`/rooli_seurantaan [rooli]` - Koko rooli seurantaan 🚀\n"
                "`/poista [nimi]` - Lopeta kanavan seuranta\n"
                "`/nollaa` - Tyhjennä kaikki seurantalistat ⚠️"
            ),
            inline=False
        )
        
        embed.add_field(
            name="⚙️ Admin-asetukset",
            value=(
                "`/aseta_tervetuloa [kanava]` - Kanava tervetuloviesteille\n"
                "`/aseta_kanava [kanava]` - Kanava striimi-ilmoituksille\n"
                "`/aseta_jasenrooli [rooli]` - Jäsen-nappi rooli\n"
                "`/massaroolitus [rooli]` - Anna rooli kaikille ⚡"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🛠️ Ekstrat & Viihde",
            value=(
                "`/kysely [kysymys]` - Luo äänestys ✅/❌\n"
                "`/vankila [jäsen]` - Heitä joku tyrmään! 🚔\n"
                "`/roolilista [rooli]` - Listaa roolin jäsenet\n"
                "`/testaa_tervetuloa` - Testaa tervetulo-tapahtumaa"
            ),
            inline=False
        )

        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.set_footer(text="TeräsBot ⚡ Pysyy pystyssä koodilla ja kofeiinilla")
        await interaction.response.send_message(embed=embed)

    # --- MODEROINTI ---
    @app_commands.command(name="tyhjenna", description="Poista viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"✅ Poistettu {len(deleted)} viestiä.")

    @app_commands.command(name="jaahy", description="Laita käyttäjä aikalisälle")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def jaahy(self, interaction: discord.Interaction, jasen: discord.Member, minuutit: int):
        duration = datetime.timedelta(minutes=minuutit)
        await jasen.timeout(duration)
        await interaction.response.send_message(f"⏳ {jasen.mention} asetettu jäähylle {minuutit} minuutiksi.")

    @app_commands.command(name="potki", description="Potki jäsen palvelimelta")
    @app_commands.checks.has_permissions(kick_members=True)
    async def potki(self, interaction: discord.Interaction, jasen: discord.Member):
        await jasen.kick()
        await interaction.response.send_message(f"👢 {jasen.name} potkittu palvelimelta.")

    # --- STRIIMIT ---
    @app_commands.command(name="tila", description="📊 Botin tila ja seurannat")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        t_m = await self.bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
        embed = discord.Embed(title="📊 Tilastot", color=discord.Color.green())
        embed.add_field(name="Seurannat", value=f"Twitch: {t_m}", inline=True)
        embed.add_field(name="⚡ Ping", value=f"{round(self.bot.latency * 1000)}ms", inline=True)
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
            await interaction.followup.send(f"✅ Lisätty seurantaan: **{nimi}**")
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
        await interaction.followup.send(f"✅ Lisätty {lisatty} striimaajaa roolista {rooli.name}.")

    @app_commands.command(name="poista", description="Poista kanava seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()})
        await interaction.response.send_message(f"🗑️ Poistettu seurannasta: {nimi}")

    @app_commands.command(name="nollaa", description="Tyhjennä kaikki seurannat")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ Kaikki seurannat nollattu.")

    # --- ASETUKSET ---
    @app_commands.command(name="aseta_kanava", description="Aseta ilmoituskanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"announcement_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ilmoitukset -> {kanava.mention}")

    @app_commands.command(name="aseta_tervetuloa", description="Aseta tervetulokanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetuloa -> {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="Aseta oletus-jäsenrooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsenrooli: {rooli.name}")

    @app_commands.command(name="massaroolitus", description="Anna rooli kaikille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        laskuri = 0
        for member in interaction.guild.members:
            if not member.bot and rooli not in member.roles:
                try:
                    await member.add_roles(rooli)
                    laskuri += 1
                except: continue
        await interaction.followup.send(f"✅ Annettiin {rooli.name} {laskuri} jäsenelle.")

    # --- EKSTRAT ---
    @app_commands.command(name="vankila", description="🚔 Heitä jäsen vankilaan!")
    async def vankila(self, interaction: discord.Interaction, jasen: discord.Member):
        embed = discord.Embed(title="🚔 POLIISI-OPERAATIO", description=f"{jasen.mention} on heitetty vankilaan!", color=0xff0000)
        embed.set_image(url="https://media.giphy.com/media/v1.Y2lkPTc5MGI3NjExM2I4bmF3ZjNqZHB3eHp4eHh4eHh4eHh4eHh4eHh4eHh4eHh4JmVwPXYxX2ludGVybmFsX2dpZl9ieV9pZCZjdD1n/v9G3NGWvEGyBXVKwZp/giphy.gif")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="kysely", description="Luo kysely")
    async def kysely(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="📊 KYSELY", description=kysymys, color=discord.Color.blue())
        embed.set_footer(text=f"Kyselyn aloitti: {interaction.user.name}")
        await interaction.response.send_message(embed=embed)
        msg = await interaction.original_response()
        await msg.add_reaction("✅")
        await msg.add_reaction("❌")

    @app_commands.command(name="roolilista", description="Listaa roolin jäsenet")
    async def roolilista(self, interaction: discord.Interaction, rooli: discord.Role):
        jasenet = [m.mention for m in rooli.members]
        txt = ", ".join(jasenet)[:1000] if jasenet else "Tyhjä"
        await interaction.response.send_message(f"**{rooli.name}** ({len(jasenet)}):\n{txt}", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="Testaa tervetulo-tapahtumaa")
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        self.bot.dispatch('member_join', interaction.user)
        await interaction.response.send_message("🚀 Testi laukaistu!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
