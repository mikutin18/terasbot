import discord
from discord import app_commands
from discord.ext import commands
import datetime

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002

    @app_commands.command(name="status", description="📊 Tarkista järjestelmien tila")
    async def status(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # 1. MongoDB tarkistus
        db_status = "✅ Yhdistetty" if hasattr(self.bot, 'config_col') and self.bot.config_col is not None else "❌ Katkos"
        
        # 2. AI-tilan tarkistus
        if hasattr(self.bot, 'ai') and self.bot.ai is not None:
            malli_nimi = getattr(self.bot, 'ai_malli', 'Gemini 2.0 Flash')
            ai_status = f"✅ Valmiina ({malli_nimi})"
        else:
            ai_status = "⚠️ Ei alustettu"
        
        # 3. Tarkistetaan onko AI-toiminnot ladattu
        muisti_status = "🧠 Aktiivinen" if self.bot.get_cog('AIToiminnot') else "🔴 Pois päältä"
        ping = round(self.bot.latency * 1000)
        
        # 4. Uptime-laskenta
        uptime = "Ei tiedossa"
        if hasattr(self.bot, 'start_time'):
            delta = datetime.datetime.now(datetime.timezone.utc) - self.bot.start_time
            hours, remainder = divmod(int(delta.total_seconds()), 3600)
            minutes, seconds = divmod(remainder, 60)
            uptime = f"{hours}h {minutes}m"

        embed = discord.Embed(
            title="🤖 TeräsBot — Järjestelmäraportti", 
            color=0x3498db,
            timestamp=discord.utils.utcnow()
        )
        
        embed.add_field(name="Viive", value=f"📡 {ping}ms", inline=True)
        embed.add_field(name="Uptime", value=f"⏱️ {uptime}", inline=True)
        embed.add_field(name="Ympäristö", value="🚀 Railway Pro", inline=True)
        
        embed.add_field(name="MongoDB", value=db_status, inline=False)
        embed.add_field(name="Gemini AI", value=ai_status, inline=False)
        embed.add_field(name="AI-Muisti", value=muisti_status, inline=True)
        
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.set_footer(text=f"Kysely: {interaction.user.name}")
        
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista komennoista")
    async def help_command(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        malli = getattr(self.bot, 'ai_malli', 'Gemini 2.0 Flash')
        
        embed = discord.Embed(
            title="TeräsBot — Ohjekirja", 
            description="Tässä on kooste botin toiminnoista. Kaikki komennot alkavat `/`-merkillä.",
            color=0x2ecc71
        )
        
        embed.add_field(
            name="🛡️ Hallinta & Moderointi", 
            value="`/tyhjenna`, `/jaahy`, `/porttikielto`, `/aseta_lokit`, `/aseta_kysymyskanava` ", 
            inline=False
        )
        
        embed.add_field(
            name="📺 Twitch-automaatio", 
            value="`/twitch_lisaa`, `/twitch_poista`, `/twitch_lista`, `/twitch_aseta_kanava` ", 
            inline=False
        )
        
        embed.add_field(
            name=f"🤖 Tekoäly ({malli})", 
            value="`/kysy`, `/testaa_kysymys`, `/vitsi` ", 
            inline=False
        )

        # UUSI KATEGORIA
        embed.add_field(
            name="🌦️ Sää", 
            value="`/sää [paikkakunta]` — Reaaliaikaiset tiedot ja AI-pukeutumisneuvot.", 
            inline=False
        )
        
        embed.add_field(
            name="🎵 Musiikki", 
            value="`/soita`, `/pysayta`, `/jono`, `/liity`, `/poistu` ", 
            inline=False
        )
        
        embed.add_field(
            name="🎲 Viihde & Yhteisö", 
            value="`/noppa`, `/synttarit`, `/tikettipaneeli`, `/raportoi` ", 
            inline=False
        )
        
        embed.set_footer(text="TeräsBot 2026 • Versio 2.9.2 (Stable)")
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        await interaction.followup.send(embed=embed)

        # Kehittäjänäkymä
        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(
                title="🛠️ KEHITTÄJÄPANEELI", 
                description="Diagnostiikka näkyy vain omistajalle.",
                color=0x00ffcc
            )
            dev_embed.add_field(
                name="Admin-työkalut", 
                value="`/status`, `/db_check`, `/servulista` ", 
                inline=False
            )
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
