import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä TeräsBotin kaikki 44 komentoa")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot — Täydellinen Ohjekirja",
            description="Tässä on listaus kaikista komennoista ja niiden toiminnoista.\nTeräsBot 2026 • Kaikki järjestelmät OK",
            color=0x2d55ff
        )

        embed.add_field(
            name="🛡️ Moderointi", 
            value="`/vankila` `/wanted` `/tyhjenna` `/jaahy` `/banni` `/unban` `/potki`", 
            inline=False
        )
        
        embed.add_field(
            name="📺 Striimit (Twitch & Kick)", 
            value="`/massatwitch` `/twitch_lisaa` `/twitch_lista` `/twitch_tyhjenna` `/kick_lisaa` `/kick_lista` `/kick_poista` `/kick_tyhjenna`", 
            inline=False
        )
        
        embed.add_field(
            name="🎲 Viihde & Fun", 
            value="`/noppa` `/kolikko` `/rakkausmittari` `/lause` `/läpsäise` `/kasipallo` `/kps` `/siteeraa` `/palvelin_info` `/sää` `/uutiset`", 
            inline=False
        )
        
        embed.add_field(
            name="⚙️ Järjestelmä & Hallinta", 
            value="`/force_sync` `/bot_restart` `/tikettipaneeli` `/tunnustus` `/kysely` `/tiivistä` (AI)", 
            inline=False
        )

        embed.add_field(
            name="🎵 Musiikki", 
            value="`/soita` `/pysäytä` `/jono` `/ohita` `/tauko` `/jatka` `/tyhjenna_jono` `/voimakkuus`", 
            inline=False
        )

        embed.add_field(
            name="🛠️ Asetukset (Admin)", 
            value="`/aseta_kysymyskanava` `/aseta_tervetulokanava` `/aseta_lokikanava` `/aseta_twitchkanava`", 
            inline=False
        )

        embed.set_footer(text="Botti on aktiivinen ja kaikki 44 komentoa on rekisteröity!")
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="force_sync", description="🔄 Pakota komentojen globaali päivitys")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync_all(self, interaction: discord.Interaction):
        """Puhdistaa ja synkronoi komennot globaalisti."""
        await interaction.response.defer(ephemeral=True)
        try:
            # Tyhjennetään ensin kaikki olemassa olevat globaalit komennot
            self.bot.tree.clear_commands(guild=None)
            
            # Synkronoidaan kaikki komennot uudelleen
            synced = await self.bot.tree.sync()
            
            await interaction.followup.send(f"✅ **LUKEMA:** {len(synced)} komentoa synkronoitu onnistuneesti!")
            print(f"Synkronoitu {len(synced)} komentoa.")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe synkronoinnissa: {e}")
            print(f"Synkronointivirhe: {e}")

    @app_commands.command(name="bot_restart", description="🔌 Käynnistä botti uudelleen (Railway)")
    @app_commands.checks.has_permissions(administrator=True)
    async def reboot(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään botti uudelleen...", ephemeral=True)
        # Tämä sulkee prosessin, jolloin Railway käynnistää sen automaattisesti uudelleen
        os._exit(0)

async def setup(bot):
    await bot.add_cog(Admin(bot))
