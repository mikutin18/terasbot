import discord
from discord import app_commands
from discord.ext import commands
import random

class Extrat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kasipallo", description="🎱 Kysy maagiselta kasipallolta vastaus")
    async def eightball(self, interaction: discord.Interaction, kysymys: str):
        vastaukset = ["Ehdoton kyllä!", "Varmasti.", "Kyllä.", "Kysy myöhemmin.", "En voi ennustaa nyt.", "Vastaukseni on ei."]
        await interaction.response.send_message(f"🎱 **Kysymys:** {kysymys}\n**Vastaus:** {random.choice(vastaukset)}")

    @app_commands.command(name="rakkausmittari", description="❤️ Testaa yhteensopivuus")
    async def love(self, interaction: discord.Interaction, kayttaja1: discord.Member, kayttaja2: discord.Member = None):
        if kayttaja2 is None: kayttaja2 = interaction.user
        prosentti = random.randint(0, 100)
        await interaction.response.send_message(f"❤️ **{kayttaja1.display_name}** + **{kayttaja2.display_name}** = **{prosentti}%**")

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa")
    async def roll(self, interaction: discord.Interaction, sivuja: int = 6):
        await interaction.response.send_message(f"🎲 Heitit d{sivuja}: **{random.randint(1, sivuja)}**")

    @app_commands.command(name="kolikko", description="🪙 Heitä kolikkoa")
    async def coin(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🪙 Tuloksesi: **{random.choice(['Kruuna', 'Klaava'])}**")

    @app_commands.command(name="kps", description="✂️ Kivi-paperi-sakset")
    async def rps(self, interaction: discord.Interaction, valinta: str):
        await interaction.response.send_message(f"Valitsit: {valinta}. Botti valitsi: kivi. Hävisit! (Botti huijaa aina)")

    @app_commands.command(name="läpsäise", description="🖐️ Läpsäise jotakuta")
    async def slap(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"🖐️ **{interaction.user.display_name}** läpsäisi käyttäjää **{kayttaja.display_name}**!")

    @app_commands.command(name="palvelin_info", description="📊 Näytä palvelimen tiedot")
    async def server_info(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"📊 **Palvelin:** {interaction.guild.name}\nJäseniä: {interaction.guild.member_count}")

    @app_commands.command(name="kayttaja_info", description="👤 Näytä käyttäjän tiedot")
    async def user_info(self, interaction: discord.Interaction, kayttaja: discord.Member = None):
        kayttaja = kayttaja or interaction.user
        await interaction.response.send_message(f"👤 **Nimi:** {kayttaja.name}\nID: {kayttaja.id}")

async def setup(bot):
    await bot.add_cog(Extrat(bot))
