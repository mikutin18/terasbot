import discord
from discord import app_commands
from discord.ext import commands
import time

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Teräsmiehen oma ID
        self.owner_id = 398595888953557002

    # --- STATUS KOMENTO ---
    @app_commands.command(name="status", description="📊 Tarkista botin ja järjestelmien tila")
    async def status(self, interaction: discord.Interaction):
        """Näyttää botin viiveen ja tietokantayhteyksien tilan."""
        
        # Tarkistetaan tietokanta (Käytetään "is not None" NotImplementedErrorin välttämiseksi)
        db_status = "✅ Yhdistetty" if self.bot.db is not None else "❌ Ei yhteyttä"
        
        # Tarkistetaan AI
        ai_status = "✅ Valmiina" if hasattr(self.bot, 'ai') and self.bot.ai is not None else "⚠️ Ei alustettu"
        
        # Lasketaan viive (ping)
        ping = round(self.bot.latency * 1000)
        
        embed = discord.Embed(
            title="🤖 TeräsBot — Järjestelmätila", 
            color=0x3498db,
            timestamp=discord.utils.utcnow()
        )
        
        embed.add_field(name="Viive (Ping)", value=f"📡 {ping}ms", inline=True)
        embed.add_field(name="Palvelimet", value=f"🏰 {len(self.bot.guilds)}", inline=True)
        embed.add_field(name="MongoDB", value=db_status, inline=False)
        embed.add_field(name="Gemini AI", value=ai_status, inline=False)
        
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.set_footer(text=f"Pyynnön suoritti: {interaction.user.name}")
        
        await interaction.response.send_message(embed=embed)

    # --- OHJE KOMENTO ---
    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista botin komennoista")
    async def help_command(self, interaction: discord.Interaction):
        """Generoi dynaamisen ohjevalikon käyttäjälle."""
        
        embed = discord.Embed(
            title="TeräsBot — Ohjekirja", 
            description="Tässä on listaus tärkeimmistä komennoista. Käytä `/` nähdäksesi kaikki vaihtoehdot.",
            color=0x2ecc71
        )
        
        # --- JULKISET KOMENNOT ---
        embed.add_field(
            name="🛡️ Moderointi & Hallinta", 
            value="`/tyhjenna`, `/jaahy`, `/aseta_lokit`, `/aseta_tervetuloa` ", 
            inline=False
        )
        
        embed.add_field(
            name="🤖 AI & Yhteisö", 
            value="`/kysely`, `/tunnustus`, `/tikettipaneeli`, `/kysy` ", 
            inline=False
        )
        
        embed.add_field(
            name="🎵 Musiikki", 
            value="`/soita`, `/pysayta`, `/jono`, `/liity`, `/poistu` ", 
            inline=False
        )
        
        embed.add_field(
            name="📺 Striimit", 
            value="`/twitch lisaa`, `/twitch lista`, `/kick lista` ", 
            inline=False
        )
        
        embed.add_field(
            name="🎲 Viihde", 
            value="`/rakkausmittari`, `/vitsi`, `/noppa`, `/ennustus` ", 
            inline=False
        )
        
        # Päivitetty versionumero
        embed.set_footer(text=f"TeräsBot 2026 • Versio 2.5.0")
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        # Lähetetään julkinen ohje
        await interaction.response.send_message(embed=embed)

        # --- KEHITTÄJÄTYÖKALUT (VAIN SINULLE) ---
        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(
                title="🛠️ KEHITTÄJÄTYÖKALUT", 
                description="Tämä paneeli näkyy vain sinulle, Teräsmies.\nKäytä `/restart` päivittääksesi botin.",
                color=0x34495e
            )
            
            dev_embed.add_field(
                name="Hallinta", 
                value="`/reload`, `/broadcast`, `/restart`, `/sync` ", 
                inline=True
            )
            
            dev_embed.add_field(
                name="Diagnostiikka", 
                value="`/status`, `/ping`, `/servulista`, `/blacklist` ", 
                inline=True
            )
            
            # Käytetään followupia, koska interaction.response on jo vastattu
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
