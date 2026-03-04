import discord
from discord import app_commands
from discord.ext import commands
import random

class Extrat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kasipallo", description="🎱 Kysy maagiselta kasipallolta vastaus")
    async def eightball(self, interaction: discord.Interaction, kysymys: str):
        vastaukset = ["Ehdoton kyllä!", "Varmasti.", "Kyllä.", "Kysy myöhemmin uudelleen.", "En voi ennustaa nyt.", "Vastaukseni on ei.", "Erittäin epätodennäköistä."]
        vastaus = random.choice(vastaukset)
        embed = discord.Embed(title="🎱 Maaginen Kasipallo", color=0x000000)
        embed.add_field(name="Kysymys:", value=kysymys, inline=False)
        embed.add_field(name="Vastaus:", value=vastaus, inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="rakkausmittari", description="❤️ Testaa yhteensopivuus")
    async def love_meter(self, interaction: discord.Interaction, kayttaja1: discord.Member, kayttaja2: discord.Member = None):
        if kayttaja2 is None: kayttaja2 = interaction.user
        prosentti = random.randint(0, 100)
        kommentti = "💖 Orastavaa kemiaa!" if prosentti > 50 else "💔 Ei toivoa."
        embed = discord.Embed(title="❤️ Rakkausmittari", description=f"**{kayttaja1.display_name}** + **{kayttaja2.display_name}**\n**{prosentti}%**\n{kommentti}", color=0xff69b4)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa")
    async def roll(self, interaction: discord.Interaction, sivuja: int = 6):
        if sivuja < 2: return await interaction.response.send_message("Vähintään 2 sivua!", ephemeral=True)
        await interaction.response.send_message(f"🎲 Heitit d{sivuja}-noppaa... tulos on **{random.randint(1, sivuja)}**!")

    @app_commands.command(name="kolikko", description="🪙 Heitä kolikkoa")
    async def coinflip(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🪙 Se on **{random.choice(['Kruuna', 'Klaava'])}**!")

    @app_commands.command(name="läpsäise", description="🖐️ Läpsäise jotakuta")
    async def slap(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"🖐️ **{interaction.user.display_name}** läpsäisi käyttäjää **{kayttaja.display_name}**!")

async def setup(bot):
    await bot.add_cog(Extrat(bot))
