import discord
from discord import app_commands
from discord.ext import commands
import random

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vankila", description="🚓 Laita käyttäjä virtuaalivankilaan")
    async def vankila(self, interaction: discord.Interaction, kayttaja: discord.Member):
        embed = discord.Embed(title="🚓 Häkki heilahti!", description=f"{kayttaja.mention} joutui kaltereiden taakse!", color=0x2b2d31)
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="wanted", description="📜 Tee käyttäjästä etsintäkuulutus")
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member):
        embed = discord.Embed(title="📜 WANTED DEAD OR ALIVE", description=f"Etsintäkuulutettu: **{kayttaja.display_name}**\nPalkkio: 10,000,000 €", color=0x8b4513)
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="palvelin_info", description="📊 Näytä palvelimen tiedot")
    async def server_info(self, interaction: discord.Interaction):
        guild = interaction.guild
        embed = discord.Embed(title=f"📊 Palvelimen Info: {guild.name}", color=0x2d55ff)
        embed.add_field(name="Jäseniä", value=guild.member_count)
        embed.add_field(name="Luotu", value=guild.created_at.strftime("%d.%m.%Y"))
        embed.add_field(name="Omistaja", value=guild.owner.mention if guild.owner else "Ei tiedossa")
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="kasipallo", description="🎱 Kysy taikapallolta")
    async def magic_8ball(self, interaction: discord.Interaction, kysymys: str):
        vastaukset = ["Ehdottomasti", "Ei todellakaan", "Ehkä", "Kysy myöhemmin uudelleen", "Kyllä", "Ei", "Siltä näyttää", "Älä luota siihen"]
        vastaus = random.choice(vastaukset)
        await interaction.response.send_message(f"🎱 **Kysymys:** {kysymys}\n💬 **Vastaus:** {vastaus}")

    @app_commands.command(name="rakkausmittari", description="❤️ Mittaa kahden käyttäjän välinen rakkaus")
    async def love_meter(self, interaction: discord.Interaction, kayttaja1: discord.Member, kayttaja2: discord.Member):
        prosentti = random.randint(0, 100)
        sydamet = "❤️" * (prosentti // 10) + "🖤" * (10 - (prosentti // 10))
        await interaction.response.send_message(f"💖 **Rakkausmittari** 💖\n{kayttaja1.mention} & {kayttaja2.mention}\nTulos: **{prosentti}%**\n{sydamet}")

    @app_commands.command(name="kolikko", description="🪙 Heitä kolikkoa (Kruuna tai Klaava)")
    async def coin_flip(self, interaction: discord.Interaction):
        tulos = random.choice(["Kruuna", "Klaava"])
        await interaction.response.send_message(f"🪙 Kolikko lensi ja tulos on: **{tulos}**!")

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa (1-6)")
    async def dice_roll(self, interaction: discord.Interaction):
        tulos = random.randint(1, 6)
        await interaction.response.send_message(f"🎲 Heitit noppaa ja sait: **{tulos}**!")

    @app_commands.command(name="kps", description="✂️ Kivi, paperi, sakset")
    async def kps(self, interaction: discord.Interaction, valinta: str):
        valinta = valinta.lower()
        vaihtoehdot = ["kivi", "paperi", "sakset"]
        if valinta not in vaihtoehdot:
            return await interaction.response.send_message("❌ Valitse: kivi, paperi tai sakset!", ephemeral=True)
        
        botin_valinta = random.choice(vaihtoehdot)
        if valinta == botin_valinta:
            tulos = "Tasapeli!"
        elif (valinta == "kivi" and botin_valinta == "sakset") or \
             (valinta == "paperi" and botin_valinta == "kivi") or \
             (valinta == "sakset" and botin_valinta == "paperi"):
            tulos = "Sinä voitit! 🎉"
        else:
            tulos = "Minä voitin! 🤖"
            
        await interaction.response.send_message(f"Tulos: Valitsit **{valinta}**, minä valitsin **{botin_valinta}**.\n{tulos}")

    @app_commands.command(name="siteeraa", description="💬 Siteeraa jotain viisasta")
    async def quote(self, interaction: discord.Interaction):
        lainaukset = [
            "Ainoa tapa tehdä hienoa työtä on rakastaa sitä mitä teet. - Steve Jobs",
            "Elämä on sitä mitä tapahtuu, kun olet kiireinen tekemään muita suunnitelmia. - John Lennon",
            "Koodi on kuin huumori. Kun sitä pitää selittää, se on huono. - Cory House"
        ]
        await interaction.response.send_message(f"📜 *\"{random.choice(lainaukset)}\"*")

    @app_commands.command(name="lause", description="😂 Generoi satunnainen hauska lause")
    async def random_sentence(self, interaction: discord.Interaction):
        subjektit = ["Koira", "Koodari", "Teräsmies", "Discord-botti", "Naapuri"]
        verbit = ["söi", "koodasi", "heitti", "piilotti", "hali"]
        objektit = ["tietokoneen", "banaanin", "modeemin", "salaisuuden", "kissan"]
        lause = f"{random.choice(subjektit)} {random.choice(verbit)} {random.choice(objektit)}!"
        await interaction.response.send_message(f"🎲 {lause}")

    @app_commands.command(name="läpsäise", description="👋 Läpsäise käyttäjää")
    async def slap(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"👋 {interaction.user.mention} läpsäisi käyttäjää {kayttaja.mention}! Ouch!")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
