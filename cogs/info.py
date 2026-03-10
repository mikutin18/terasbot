import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # VARMISTA ETTÄ TÄMÄ ON SINUN ID:
        self.owner_id = 398595888953557002

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista komennoista")
    async def help_command(self, interaction: discord.Interaction):
        # Julkinen embed
        embed = discord.Embed(title="TeräsBot - Ohjekirja", color=0x2ecc71)
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna`, `/banni`, `/jaahy`", inline=False)
        embed.add_field(name="🎶 Musiikki", value="`/soita`, `/pysäytä`, `/liity`", inline=False)
        embed.add_field(name="🤖 AI & Tasot", value="`/paivankysymys`, `/vitsi`, `/taso` (UUSI!)", inline=False)
        embed.set_footer(text="Käytä /komento suorittaaksesi toiminnon.")

        await interaction.response.send_message(embed=embed)

        # DEBUG: Tulostetaan logiin kuka komentoa käyttää (vain jos ei toimi)
        print(f"DEBUG: Ohje-komentoa käytti {interaction.user.name} ID:llä {interaction.user.id}")

        # Salainen osa
        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(title="🛠️ KEHITTÄJÄTYÖKALUT", color=0x34495e)
            dev_embed.add_field(name="Hallinta", value="`/reboot`, `/palvelimet`, `/broadcast`, `/force_sync`")
            dev_embed.add_field(name="Asetukset", value="`/ai_asetukset`, `/aseta_paivankysymys`", inline=False)
            dev_embed.add_field(name="Järjestelmä", value="`/statsit`, `/tietoa`", inline=False)
            
            # followup.send on pakollinen, koska response.send_message on jo käytetty yllä
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
