import discord
from discord import app_commands
from discord.ext import commands
import random

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="rakkausmittari", description="💖 Testaa yhteensopivuus kahden käyttäjän välillä")
    async def love(self, interaction: discord.Interaction, kohde: discord.Member):
        if kohde.id == interaction.user.id:
            return await interaction.response.send_message("💖 Itserakkaus on tärkeää, mutta tämä mittari vaatii kaksi eri henkilöä!", ephemeral=True)

        prosentti = random.randint(0, 100)
        
        if prosentti > 90:
            kommentti = "Täydellinen pari! 💍"
            color = 0xff1493 # Deep Pink
        elif prosentti > 50:
            kommentti = "Potentiaalia löytyy... 😉"
            color = 0xff69b4 # Hot Pink
        else:
            kommentti = "Ehkä pysytte vain ystävinä. 💔"
            color = 0xa9a9a9 # Dark Gray

        # Rakennetaan visuaalinen mittari (10 palkkia)
        taytetty = prosentti // 10
        mittari = "❤️" * taytetty + "🖤" * (10 - taytetty)

        embed = discord.Embed(
            title="💖 Rakkausmittari",
            description=f"**{interaction.user.display_name}** + **{kohde.display_name}**",
            color=color
        )
        embed.add_field(name="Tulos", value=f"**{prosentti}%**", inline=True)
        embed.add_field(name="Analyysi", value=kommentti, inline=True)
        embed.add_field(name="Mittari", value=mittari, inline=False)
        embed.set_footer(text="TeräsBot Matchmaker")
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa")
    async def noppa(self, interaction: discord.Interaction, sivut: int = 6):
        """Heittää noppaa (oletuksena 6 sivua)."""
        if sivut < 2:
            return await interaction.response.send_message("❌ Nopassa on oltava vähintään 2 sivua!", ephemeral=True)
        
        tulos = random.randint(1, sivut)
        await interaction.response.send_message(f"🎲 Heitit **D{sivut}** nopan. Tulos: **{tulos}**")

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
            "Mitä kello sanoi, kun se putosi lattialle? - Tuli kello-kuusi.",
            "Miksi koodaaja ei pidä ulkoilmasta? Siellä on liikaa bugeja.",
            "Miksi sähköasentajat ovat aina iloisia? Heillä on hyvä jännite elämässä."
        ]
        await interaction.response.send_message(f"😄 {random.choice(vitsit)}")

    @app_commands.command(name="ennustus", description="🔮 Kysy kristallipallolta")
    async def ennustus(self, interaction: discord.Interaction, kysymys: str):
        vastaukset = [
            "Kyllä varmasti!", "Ei missään nimessä.", "Ehkäpä...", 
            "Kysy myöhemmin uudelleen.", "Näyttää hyvältä!", 
            "En usko.", "Kaikki merkit viittaavat kyllään.",
            "Parempi ettei kerrota nyt.", "Erittäin todennäköistä."
        ]
        
        embed = discord.Embed(title="🔮 Kristallipallo", color=0x9b59b6, timestamp=discord.utils.utcnow())
        embed.add_field(name="Kysymys:", value=kysymys, inline=False)
        embed.add_field(name="Vastaus:", value=f"**{random.choice(vastaukset)}**", inline=False)
        embed.set_footer(text=f"Kysyjänä {interaction.user.display_name}")
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="läpsäise", description="✋ Läpsäise käyttäjää leikillään")
    async def slap(self, interaction: discord.Interaction, kohde: discord.Member):
        if kohde.id == self.bot.user.id:
            return await interaction.response.send_message("✋ Yritit läpsäistä minua? *Väistää taitavasti ja tarjoaa keksit.* 🍪")
        
        tehosteet = [
            "Auts!", "Se varmasti tuntui.", "Melkoinen isku!", 
            "Ooh, moderaattorit katsokaa!", "Suoraan poskelle.", 
            "Kuin elokuvissa!"
        ]
            
        await interaction.response.send_message(
            f"✋ {interaction.user.mention} läpsäisi käyttäjää {kohde.mention}! {random.choice(tehosteet)}"
        )

async def setup(bot):
    await bot.add_cog(Viihde(bot))
