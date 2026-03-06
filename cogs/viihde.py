import discord
from discord import app_commands
from discord.ext import commands
import random

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa (1-6)")
    async def dice_roll(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🎲 Heitit noppaa ja sait: **{random.randint(1, 6)}**!")

    @app_commands.command(name="kolikko", description="🪙 Kruuna vai klaava")
    async def coin_flip(self, interaction: discord.Interaction):
        tulos = random.choice(["Kruuna", "Klaava"])
        await interaction.response.send_message(f"🪙 Kolikko lensi ja tulos on: **{tulos}**!")

    @app_commands.command(name="rakkausmittari", description="❤️ Mittaa kahden käyttäjän välinen rakkaus")
    async def love_meter(self, interaction: discord.Interaction, kayttaja1: discord.Member, kayttaja2: discord.Member):
        prosentti = random.randint(0, 100)
        sydamet = "❤️" * (prosentti // 10) + "🖤" * (10 - (prosentti // 10))
        await interaction.response.send_message(f"💖 **Rakkausmittari** 💖\n{kayttaja1.mention} & {kayttaja2.mention}\nTulos: **{prosentti}%**\n{sydamet}")

    @app_commands.command(name="lause", description="😂 Generoi satunnainen hauska lause")
    async def random_sentence(self, interaction: discord.Interaction):
        subjektit = ["Koira", "Koodari", "Teräsmies", "Discord-botti"]
        verbit = ["söi", "koodasi", "heitti", "hali"]
        objektit = ["tietokoneen", "banaanin", "modeemin", "kissan"]
        await interaction.response.send_message(f"🎲 {random.choice(subjektit)} {random.choice(verbit)} {random.choice(objektit)}!")

    @app_commands.command(name="läpsäise", description="👋 Läpsäise käyttäjää")
    async def slap(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"👋 {interaction.user.mention} läpsäisi käyttäjää {kayttaja.mention}!")

    @app_commands.command(name="kasipallo", description="🎱 Kysy taikapallolta")
    async def magic_8ball(self, interaction: discord.Interaction, kysymys: str):
        vastaukset = ["Ehdottomasti", "Ei todellakaan", "Ehkä", "Kyllä", "Ei", "Älä luota siihen"]
        await interaction.response.send_message(f"🎱 **Kysymys:** {kysymys}\n💬 **Vastaus:** {random.choice(vastaukset)}")

    @app_commands.command(name="kps", description="✂️ Kivi, paperi, sakset")
    async def kps(self, interaction: discord.Interaction, valinta: str):
        vaihtoehdot = ["kivi", "paperi", "sakset"]
        botin_valinta = random.choice(vaihtoehdot)
        await interaction.response.send_message(f"Valitsit **{valinta}**, minä valitsin **{botin_valinta}**.")

    @app_commands.command(name="siteeraa", description="💬 Siteeraa jotain viisasta")
    async def quote(self, interaction: discord.Interaction):
        lainaukset = ["Koodi on kuin huumori. Kun sitä pitää selittää, se on huono.", "Älä unta nää."]
        await interaction.response.send_message(f"📜 *\"{random.choice(lainaukset)}\"*")

    @app_commands.command(name="palvelin_info", description="📊 Näytä palvelimen tiedot")
    async def server_info(self, interaction: discord.Interaction):
        embed = discord.Embed(title=f"📊 Palvelin: {interaction.guild.name}", color=0x2d55ff)
        embed.add_field(name="Jäseniä", value=interaction.guild.member_count)
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Viihde(bot))
