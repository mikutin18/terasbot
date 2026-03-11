import discord
from discord import app_commands
from discord.ext import commands
import random

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="rakkausmittari", description="💖 Testaa yhteensopivuus kahden käyttäjän välillä")
    async def love(self, interaction: discord.Interaction, kohde: discord.Member):
        prosentti = random.randint(0, 100)
        
        # Dynaaminen palaute prosentin mukaan
        if prosentti > 90:
            kommentti = "Täydellinen pari! 💍"
        elif prosentti > 50:
            kommentti = "Potentiaalia löytyy... 😉"
        else:
            kommentti = "Ehkä pysytte vain ystävinä. 💔"

        sydamet = "❤️" * (prosentti // 10)
        if not sydamet: sydamet = "🖤"

        embed = discord.Embed(
            title="💖 Rakkausmittari",
            description=f"**{interaction.user.display_name}** + **{kohde.display_name}**",
            color=0xff69b4
        )
        embed.add_field(name="Tulos", value=f"{prosentti}%", inline=True)
        embed.add_field(name="Analyysi", value=kommentti, inline=True)
        embed.add_field(name="Mittari", value=sydamet, inline=False)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa")
    async def noppa(self, interaction: discord.Interaction):
        tulos = random.randint(1, 6)
        await interaction.response.send_message(f"🎲 Nopan tulos: **{tulos}**")

    @app_commands.command(name="kolikko", description="🪙 Heitä kolikkoa")
    async def kolikko(self, interaction: discord.Interaction):
        tulos = random.choice(["Kruuna", "Klaava"])
        await interaction.response.send_message(f"🪙 Kolikko lensi: **{tulos}**")

    @app_commands.command(name="vitsi", description="🤣 Kerro satunnainen vitsi")
    async def vitsi(self, interaction: discord.Interaction):
        vitsit = [
            "Miksi tietokone meni lääkäriin? Sillä oli virus.",
            "Mitä yhteistä on tietokoneella ja pakastealtaalla? Molemmat menevät jumiin, jos niihin koskee liikaa.",
            "Miksi it-miehet eivät harrasta hiihtoa? Koska he pelkäävät Windowsin jäätymistä.",
            "Mikä on hämähäkkimiehen lempiauto? Seitti-auto.",
            "Mitä kello sanoi, kun se putosi lattialle? - Tuli kello-kuusi."
        ]
        await interaction.response.send_message(f"😄 {random.choice(vitsit)}")

    @app_commands.command(name="ennustus", description="🔮 Kysy kristallipallolta")
    async def ennustus(self, interaction: discord.Interaction, kysymys: str):
        vastaukset = [
            "Kyllä varmasti!", "Ei missään nimessä.", "Ehkäpä...", 
            "Kysy myöhemmin uudelleen.", "Näyttää hyvältä!", 
            "En usko.", "Kaikki merkit viittaavat kyllään."
        ]
        
        embed = discord.Embed(title="🔮 Kristallipallo", color=0x9b59b6)
        embed.add_field(name="Kysymys:", value=kysymys, inline=False)
        embed.add_field(name="Vastaus:", value=random.choice(vastaukset), inline=False)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="läpsäise", description="✋ Läpsäise käyttäjää")
    async def slap(self, interaction: discord.Interaction, kohde: discord.Member):
        if kohde.id == self.bot.user.id:
            return await interaction.response.send_message("✋ Yritit läpsäistä minua? *Väistää taitavasti.*")
            
        await interaction.response.send_message(f"✋ {interaction.user.mention} läpsäisi käyttäjää {kohde.mention}! Auts.")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
