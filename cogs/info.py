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
        
        # Kerrotaan Discordille, että vastaus on tulossa (estää timeoutin)
        await interaction.response.defer()
        
        # Tarkistetaan tietokanta (is not None NotImplementedErrorin välttämiseksi)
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
        
        # Käytetään followupia, koska käytimme deferiä
        await interaction.followup.send(embed=embed)

    # --- OHJE KOMENTO ---
    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista botin komennoista")
    async def help_command(self, interaction: discord.Interaction):
        """Generoi dynaamisen ohjevalikon käyttäjälle."""
        
        # Estetään "Unknown Interaction" -virhe varaamalla vastausvuoro
        await interaction.response.defer()
        
        embed = discord.Embed(
            title="TeräsBot — Ohjekirja", 
            description="Tässä on listaus tärkeimmistä komennoista. Käytä `/` nähdäksesi kaikki vaihtoehdot.",
            color=0x2ecc71
        )
        
        # --- MODEROINTI ---
        embed.add_field(
            name="🛡️ Moderointi & Hallinta", 
            value="`/tyhjenna`, `/jaahy`, `/porttikielto`, `/unban`, `/potkut`, `/bannilista` ", 
            inline=False
        )
        
        # --- ASETUKSET ---
        embed.add_field(
            name="🛠️ Järjestelmäasetukset", 
            value="`/aseta_lokit`, `/aseta_tervetuloa`, `/aseta_raportit`, `/aseta_paivankysymys` ", 
            inline=False
        )
        
        # --- AI & YHTEISÖ ---
        embed.add_field(
            name="🤖 AI & Yhteisö", 
            value="`/kysy`, `/aseta_ai_keskustelu`, `/tikettipaneeli`, `/synttarit` ", 
            inline=False
        )
        
        # --- MUSIIKKI ---
        embed.add_field(
            name="🎵 Musiikki", 
            value="`/soita`, `/pysayta`, `/jono`, `/liity`, `/poistu` ", 
            inline=False
        )
        
        # --- VIIHDE ---
        embed.add_field(
            name="🎲 Viihde & Striimit", 
            value="`/vitsi`, `/noppa`, `/rakkausmittari`, `/twitch lisaa`, `/kick lista` ", 
            inline=False
        )
        
        embed.set_footer(text="TeräsBot 2026 • Versio 2.6.1")
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        # Lähetetään julkinen ohje
        await interaction.followup.send(embed=embed)

        # --- KEHITTÄJÄTYÖKALUT (VAIN SINULLE) ---
        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(
                title="🛠️ KEHITTÄJÄTYÖKALUT", 
                description="Tämä paneeli näkyy vain sinulle, Teräsmies.",
                color=0x34495e
            )
            
            dev_embed.add_field(
                name="Botin hallinta", 
                value="`/restart`, `/reload`, `/sync`, `/broadcast`, `/stats` ", 
                inline=False
            )
            
            # Lähetetään kehittäjäohje vain sinulle (ephemeral=True toimii followupillakin)
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
