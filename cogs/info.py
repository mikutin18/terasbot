import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Vaihda tämä omaan ID:hesi, jos se muuttuu
        self.owner_id = 398595888953557002

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista botin komennoista")
    async def help_command(self, interaction: discord.Interaction):
        """Generoi dynaamisen ohjevalikon käyttäjälle."""
        
        embed = discord.Embed(
            title="TeräsBot — Ohjekirja", 
            description="Tässä on listaus käytettävissä olevista komennoista. Käytä `/` nähdäksesi tarkemmat ohjeet kullekin komennolle.",
            color=0x2ecc71
        )
        
        embed.add_field(
            name="🛡️ Moderointi", 
            value="`/tyhjenna`, `/jaahy`, `/estä_käyttäjä`, `/poista_esto` ", 
            inline=False
        )
        
        embed.add_field(
            name="🤖 AI & Järjestelmä", 
            value="`/aseta_paivankysymys`, `/tikettipaneeli`, `/kysely`, `/tunnustus` ", 
            inline=False
        )
        
        embed.add_field(
            name="🎵 Musiikki", 
            value="`/soita`, `/pysäytä`, `/jono`, `/liity`, `/poistu` ", 
            inline=False
        )
        
        embed.add_field(
            name="📺 Striimit & Somat", 
            value="`/twitch_lisaa`, `/kick_lista`, `/tiktok_seuranta` ", 
            inline=False
        )
        
        embed.add_field(
            name="🎲 Viihde & Fun", 
            value="`/rakkausmittari`, `/vitsi`, `/noppa`, `/ennustus`, `/lause` ", 
            inline=False
        )
        
        embed.set_footer(text=f"TeräsBot 2026 • Versio 2.1.0")
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        # Lähetetään julkinen ohje
        await interaction.response.send_message(embed=embed)

        # Jos käyttäjä on kehittäjä, lähetetään salainen hallintavalikko (ephemeral)
        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(
                title="🛠️ KEHITTÄJÄTYÖKALUT", 
                description="Nämä komennot näkyvät vain sinulle.",
                color=0x34495e
            )
            
            dev_embed.add_field(
                name="Hallinta", 
                value="`/restart`, `/shutdown`, `/sync`, `/broadcast` ", 
                inline=True
            )
            
            dev_embed.add_field(
                name="Diagnostiikka", 
                value="`/stats`, `/ping`, `/tietoa` ", 
                inline=True
            )
            
            # Käytetään followupia, koska interaction.response on jo käytetty yllä
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
