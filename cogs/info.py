import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Teräsmiehen oma ID
        self.owner_id = 398595888953557002

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista botin komennoista")
    async def help_command(self, interaction: discord.Interaction):
        """Generoi dynaamisen ohjevalikon käyttäjälle."""
        
        embed = discord.Embed(
            title="TeräsBot — Ohjekirja", 
            description="Tässä on listaus tärkeimmistä komennoista. Voit kirjoittaa `/` nähdäksesi kaikki komennot aakkosjärjestyksessä.",
            color=0x2ecc71
        )
        
        # Päivitin komentojen nimet täsmäämään aiemmin luotuihin koodipohjiin
        embed.add_field(
            name="🛡️ Moderointi", 
            value="`/tyhjenna`, `/jaahy`, `/admin_stats` ", 
            inline=False
        )
        
        embed.add_field(
            name="🤖 AI & Järjestelmä", 
            value="`/tikettipaneeli`, `/kysely`, `/tunnustus`, `/aseta_tervetuloa_kanava` ", 
            inline=False
        )
        
        embed.add_field(
            name="🎵 Musiikki", 
            value="`/soita`, `/pysayta`, `/jono`, `/liity`, `/poistu` ", 
            inline=False
        )
        
        embed.add_field(
            name="📺 Striimit", 
            value="`/twitch lista`, `/twitch lisaa`, `/striimi_kanava`, `/kick lista` ", 
            inline=False
        )
        
        embed.add_field(
            name="🎲 Viihde & Fun", 
            value="`/rakkausmittari`, `/vitsi`, `/noppa`, `/ennustus`, `/lasayta` ", 
            inline=False
        )
        
        embed.set_footer(text=f"TeräsBot 2026 • Versio 2.1.0")
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        # Lähetetään julkinen ohje
        await interaction.response.send_message(embed=embed)

        # Jos käyttäjä on kehittäjä (Sinä), lähetetään kehittäjävalikko (ephemeral)
        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(
                title="🛠️ KEHITTÄJÄTYÖKALUT", 
                description="Tämä paneeli näkyy vain sinulle, Teräsmies.",
                color=0x34495e
            )
            
            dev_embed.add_field(
                name="Hallinta", 
                value="`/restart`, `/sync` (päivittää komennot)", 
                inline=True
            )
            
            dev_embed.add_field(
                name="Diagnostiikka", 
                value="`/stats`, `/ping` ", 
                inline=True
            )
            
            # Followup on oikea tapa, jos halutaan toinen viesti saman interactionin aikana
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
