import discord
from discord.ext import commands
from discord import app_commands
import aiohttp

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_twitch_user_id(self, nickname):
        """Hakee Twitch-käyttäjän ID:n nimen perusteella."""
        if not self.bot.twitch_token:
            await self.bot.get_twitch_token()
        
        headers = {
            "Client-ID": os.getenv("TWITCH_ID"),
            "Authorization": f"Bearer {self.bot.twitch_token}"
        }
        async with self.bot.session.get(f"https://api.twitch.tv/helix/users?login={nickname}", headers=headers) as resp:
            data = await resp.json()
            if data.get("data"):
                return data["data"][0]["id"]
        return None

    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja",
            description="Tässä on kattava listaus komennoista kategorioittain. Kaikki komennot alkavat vinoviivalla `/`.",
            color=0x2d55ff
        )
        embed.add_field(
            name="🛡️ Moderointi & Tila",
            value="`/tyhjenna` • Poista viestejä\n`/jaahy` • Aikalisä jäsenelle\n`/potki` • Poista jäsen\n`/tila` • Botin tilastot ja ping 📊",
            inline=False
        )
        embed.add_field(
            name="🎥 Striimi-ilmoitukset",
            value="`/twitch_lisaa` • Lisää kanava\n`/rooli_seurantaan` • Koko rooli seurantaan 🚀\n`/poista` • Lopeta seuranta\n`/nollaa` • Tyhjennä listat",
            inline=False
        )
        embed.add_field(
            name="⚙️ Admin-asetukset",
            value="`/aseta_kanava` • Ilmoituskanava\n`/aseta_tervetuloa` • Tervetulokanava\n`/aseta_jasenrooli` • Jäsen-nappi\n`/aseta_striimaajarooli` • Striimaaja-nappi\n`/massaroolitus` • Roolit kaikille⚡\n`/testaa_tervetuloa` • Testaa kuvaa ✅",
            inline=False
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.set_footer(text="TeräsBot ⚡ Pysyy pystyssä koodilla ja kofeiinilla")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tila", description="📊 Botin tila")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        t_m = await self.bot.twitch_col.count_documents({})
        k_m = await self.bot.kick_col.count_documents({})
        embed = discord.Embed(title="📊 Tilastot", color=discord.Color.green())
        embed.add_field(name="Seurannat", value=f"Twitch: {t_m}\nKick: {k_m}", inline=True)
        embed.add_field(name="⚡ Ping", value=f"{round(self.bot.latency * 1000)}ms", inline=True)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Lisää roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        lisatty, virheet = 0, 0
        
        for member in rooli.members:
            nimi_lower = member.name.lower()
            # 1. Tallennetaan tietokantaan
            exists = await self.bot.twitch_col.find_one({"guild_id": interaction.guild.id, "nimi": nimi_lower})
            if not exists:
                await self.bot.twitch_col.insert_one({"guild_id": interaction.guild.id, "nimi": nimi_lower, "lisatty_by": interaction.user.name})
                
                # 2. Automatisoidaan Twitch EventSub -tilaus
                user_id = await self.get_twitch_user_id(nimi_lower)
                if user_id:
                    await self.bot.subscribe_twitch(user_id)
                    lisatty += 1
                else:
                    virheet += 1
        
        await interaction.followup.send(f"✅ Valmis! Lisätty seurantaan: **{lisatty}** striimaajaa. (Virheitä: {virheet})")

    @app_commands.command(name="aseta_kanava", description="Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"announcement_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ilmoituskanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_tervetuloa", description="Aseta kanava tervetulokuville")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="Rooli Jäsen-napista")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli", description="Rooli Striimaaja-napista")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="massaroolitus", description="Anna rooli kaikille jäsenille")
    @app_commands.choices(rooli_tyyppi=[
        app_commands.Choice(name="Jäsen", value="member_role_id"),
        app_commands.Choice(name="Striimaaja", value="streamer_role_id")
    ])
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli_tyyppi: app_commands.Choice[str]):
        await interaction.response.defer(ephemeral=True)
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        if not config or rooli_tyyppi.value not in config:
            return await interaction.followup.send("❌ Roolia ei ole asetettu!")
        rooli = interaction.guild.get_role(int(config[rooli_tyyppi.value]))
        laskuri = 0
        for member in interaction.guild.members:
            if not member.bot and rooli not in member.roles:
                try:
                    await member.add_roles(rooli)
                    laskuri += 1
                except: continue
        await interaction.followup.send(f"✅ Annettiin **{rooli.name}** yhteensä **{laskuri}** jäsenelle.")

    @app_commands.command(name="roolilista", description="Listaa roolin omaavat jäsenet")
    async def roolilista(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        jasenet = [m.mention for m in rooli.members]
        maara = len(jasenet)
        txt = ", ".join(jasenet)[:1000] if jasenet else "Ei jäseniä."
        embed = discord.Embed(title=f"Rooli: {rooli.name}", description=f"Jäseniä: {maara}", color=rooli.color)
        embed.add_field(name="Käyttäjät", value=txt)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="testaa_tervetuloa", description="✅ Testaa tervetulokuvaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        self.bot.dispatch('member_join', interaction.user)
        await interaction.response.send_message("🚀 Testiviesti laukaistu!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
