import discord
from discord import app_commands
from discord.ext import commands
import datetime

# --- APUA-VALIKKO (Dropdown) ---
class HelpSelect(discord.ui.Select):
    def __init__(self, bot):
        self.bot = bot
        options = [
            discord.SelectOption(label="Yleiset & Info", description="Botin tila ja perustiedot", emoji="ℹ️"),
            discord.SelectOption(label="Moderointi", description="Työkalut ylläpidolle", emoji="🛡️"),
            discord.SelectOption(label="Tekoäly & Viihde", description="AI-kysymykset ja hauskanpito", emoji="🤖"),
            discord.SelectOption(label="Tiketit & Raportit", description="Tuki ja ilmoitukset", emoji="🎫"),
            discord.SelectOption(label="Musiikki", description="Musiikkikomennot", emoji="🎵"),
        ]
        super().__init__(placeholder="Valitse kategoria tästä...", options=options)

    async def callback(self, interaction: discord.Interaction):
        # Määritetään sisällöt eri kategorioille
        valinta = self.values[0]
        embed = discord.Embed(title=f"Ohje: {valinta}", color=0x3498db)

        if valinta == "Yleiset & Info":
            embed.description = "`/status` - Tarkista botin tila\n`/ohje` - Avaa tämä valikko"
        elif valinta == "Moderointi":
            embed.description = "`/tyhjenna` - Poista viestejä\n`/jaahy` - Anna jäähyä\n`/porttikielto` - Bännää käyttäjä\n`/aseta_lokit` - Määritä lokikanava"
        elif valinta == "Tekoäly & Viihde":
            embed.description = "`/kysy` - Kysy AI:lta\n`/vitsi` - Kuule vitsi\n`/saa` - Sääennuste\n`/vankila` - Laita joku häkkiin\n`/wanted` - Etsintäkuulutus"
        elif valinta == "Tiketit & Raportit":
            embed.description = "`/tikettipaneeli` - Luo tikettinappi\n`/raportoi` - Lähetä raportti\n`/aseta_raportit` - Määritä raporttikanava"
        elif valinta == "Musiikki":
            embed.description = "`/soita` - Lisää kappale\n`/pysayta` - Lopeta musiikki\n`/jono` - Katso soittolista"

        await interaction.response.edit_message(embed=embed)

class HelpView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=180)
        self.add_item(HelpSelect(bot))

# --- COG: INFO ---
class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002

    @app_commands.command(name="status", description="📊 Tarkista järjestelmien tila")
    async def status(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # MongoDB tarkistus
        db_status = "✅ Yhdistetty" if hasattr(self.bot, 'config_col') else "❌ Katkos"
        
        # AI-tila (Groq/Gemini)
        ai_status = "✅ Aktiivinen (Groq)" if os.getenv("GROQ_API_KEY") else "⚠️ Ei alustettu"
        
        ping = round(self.bot.latency * 1000)
        
        # Uptime
        uptime = "Ei tiedossa"
        if hasattr(self.bot, 'start_time'):
            delta = datetime.datetime.now(datetime.timezone.utc) - self.bot.start_time
            hours, remainder = divmod(int(delta.total_seconds()), 3600)
            minutes, _ = divmod(remainder, 60)
            uptime = f"{hours}h {minutes}m"

        embed = discord.Embed(title="🤖 TeräsBot — Järjestelmäraportti", color=0x3498db)
        embed.add_field(name="Viive", value=f"📡 {ping}ms", inline=True)
        embed.add_field(name="Uptime", value=f"⏱️ {uptime}", inline=True)
        embed.add_field(name="Ympäristö", value="🚀 Railway", inline=True)
        embed.add_field(name="Järjestelmät", value=f"Tietokanta: {db_status}\nAI: {ai_status}", inline=False)
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="apua", description="📖 Näytä interaktiivinen listaus komennoista")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="TeräsBot — Ohjekirja", 
            description="Valitse alta kategoria nähdäksesi komennot. Kaikki komennot alkavat `/` merkillä.",
            color=0x2ecc71
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.set_footer(text="TeräsBot 2026 • Versio 3.0 (Interactive)")

        await interaction.response.send_message(embed=embed, view=HelpView(self.bot))

async def setup(bot):
    await bot.add_cog(Info(bot))
