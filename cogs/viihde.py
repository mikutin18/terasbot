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
        sydamet = "❤️" * (prosentti // 10) or "💔"
        await interaction.response.send_message(f"💘 **{interaction.user.display_name}** + **{kohde.display_name}** = {prosentti}% \n{sydamet}")

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa")
    async def noppa(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🎲 Nopan tulos: {random.randint(1, 6)}")

    @app_commands.command(name="kolikko", description="🪙 Heitä kolikkoa")
    async def kolikko(self, interaction: discord.Interaction):
        tulos = random.choice(["Kruuna", "Claava"])
        await interaction.response.send_message(f"🪙 Kolikko lensi: **{tulos}**")

    @app_commands.command(name="vitsi", description="🤣 Kerro satunnainen vitsi")
    async def vitsi(self, interaction: discord.Interaction):
        vitsit = [
            "Miksi tietokone meni lääkäriin? Sillä oli virus.",
            "Mitä yhteistä on tietokoneella ja pakastealtaalla? Molemmat menevät jumiin, jos niihin koskee liikaa.",
            "Miksi it-miehet eivät harrasta hiihtoa? Koska he pelkäävät Windowsin jäätymistä."
        ]
        await interaction.response.send_message(f"😄 {random.choice(vitsit)}")

    @app_commands.command(name="ennustus", description="🔮 Kysy kristallipallolta")
    async def ennustus(self, interaction: discord.Interaction, kysymys: str):
        vastaukset = ["Kyllä varmasti!", "Ei missään nimessä.", "Ehkäpä...", "Kysy myöhemmin uudelleen.", "Näyttää hyvältä!"]
        await interaction.response.send_message(f"🔮 **Kysymys:** {kysymys}\n**Vastaus:** {random.choice(vastaukset)}")

    @app_commands.command(name="lause", description="📝 Generoi satunnainen lause")
    async def lause(self, interaction: discord.Interaction):
        alku = ["Sinä olet", "Ehkäpä huomenna", "Tämä botti on"]
        loppu = ["paras!", "outo.", "vauhdissa."]
        await interaction.response.send_message(f"💬 {random.choice(alku)} {random.choice(loppu)}")

    @app_commands.command(name="lapsaise", description="✋ Läpsäise käyttäjää")
    async def slap(self, interaction: discord.Interaction, kohde: discord.Member):
        await interaction.response.send_message(f"✋ {interaction.user.mention} läpsäisi käyttäjää {kohde.mention}! Auts.")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
