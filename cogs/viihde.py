import discord
from discord import app_commands
from discord.ext import commands
import random
import os

# Korvaa tämä omalla Discord-palvelimesi ID:llä
OMA_PALVELIN = discord.Object(id=1022550705619337256)

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # Virheenkäsittelijä cooldowneille
    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.CommandOnCooldown):
            await interaction.response.send_message(
                f"⏳ Ota rauhassa! Tämä komento on jäähyllä. Yritä uudelleen **{error.retry_after:.1f}** sekunnin kuluttua.", 
                ephemeral=True
            )
        else:
            print(f"Virhe komennossa: {error}")

    # ==========================================
    # GLOBAALIT KOMENNOT (Näkyvät kaverilla ja sinulla)
    # ==========================================

    @app_commands.command(name="wanted", description="📜 Tee käyttäjästä etsintäkuulutus satunnaisella palkkiolla")
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member):
        palkkio_maara = random.randint(100000, 50000000)
        muotoiltu_palkkio = f"{palkkio_maara:,} €".replace(",", " ")

        embed = discord.Embed(
            title="📜 WANTED DEAD OR ALIVE", 
            description=f"Etsintäkuulutettu: **{kayttaja.display_name}**\nPalkkio: {muotoiltu_palkkio}", 
            color=0x8b4513
        )
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="rakkausmittari", description="❤️ Mittaa kahden käyttäjän välinen rakkaus")
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def love_meter(self, interaction: discord.Interaction, kayttaja1: discord.Member, kayttaja2: discord.Member):
        prosentti = random.randint(0, 100)
        sydamet = "❤️" * (prosentti // 10) + "🖤" * (10 - (prosentti // 10))
        await interaction.response.send_message(f"💖 **Rakkausmittari** 💖\n{kayttaja1.mention} & {kayttaja2.mention}\nTulos: **{prosentti}%**\n{sydamet}")

    @app_commands.command(name="kolikko", description="🪙 Heitä kolikkoa (Kruuna tai Klaava)")
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def coin_flip(self, interaction: discord.Interaction):
        tulos = random.choice(["Kruuna", "Klaava"])
        await interaction.response.send_message(f"🪙 Kolikko lensi ja tulos on: **{tulos}**!")

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa (1-6)")
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def dice_roll(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🎲 Heitit noppaa ja sait: **{random.randint(1, 6)}**!")

    @app_commands.command(name="kps", description="✂️ Kivi, paperi, sakset")
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def kps(self, interaction: discord.Interaction, valinta: str):
        valinta = valinta.lower()
        vaihtoehdot = ["kivi", "paperi", "sakset"]
        if valinta not in vaihtoehdot:
            return await interaction.response.send_message("❌ Valitse: kivi, paperi tai sakset!", ephemeral=True)
        botin_valinta = random.choice(vaihtoehdot)
        if valinta == botin_valinta: tulos = "Tasapeli!"
        elif (valinta == "kivi" and botin_valinta == "sakset") or (valinta == "paperi" and botin_valinta == "kivi") or (valinta == "sakset" and botin_valinta == "paperi"):
            tulos = "Sinä voitit! 🎉"
        else: tulos = "Minä voitin! 🤖"
        await interaction.response.send_message(f"Valitsit **{valinta}**, minä valitsin **{botin_valinta}**.\n{tulos}")

    @app_commands.command(name="siteeraa", description="💬 Siteeraa jotain viisasta")
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def quote(self, interaction: discord.Interaction):
        lainaukset = ["Ainoa tapa tehdä hienoa työtä on rakastaa sitä mitä teet.", "Elämä on sitä mitä tapahtuu, kun olet kiireinen tekemään muita suunnitelmia.", "Koodi on kuin huumori. Kun sitä pitää selittää, se on huono."]
        await interaction.response.send_message(f"📜 *\"{random.choice(lainaukset)}\"*")

    @app_commands.command(name="lause", description="📝 Generoi satunnainen arkipäiväinen lause")
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def random_sentence(self, interaction: discord.Interaction):
        # Haetaan tiedosto tarkasti cogs-kansion sisältä
        tiedosto_polku = os.path.join(os.path.dirname(__file__), "lauseet.txt")
        try:
            with open(tiedosto_polku, "r", encoding="utf-8") as f:
                tilanteet = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            return await interaction.response.send_message("❌ Lauseet-tiedostoa ei löytynyt cogien kansiosta!", ephemeral=True)

        if not tilanteet:
            return await interaction.response.send_message("❌ Tiedosto on tyhjä!", ephemeral=True)

        valittu_lause = random.choice(tilanteet)
        await interaction.response.send_message(f"**{interaction.user.display_name}** {valittu_lause}")

    @app_commands.command(name="vitsi", description="😂 Kerro huono puujalkavitsi")
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def joke(self, interaction: discord.Interaction):
        vitsit = [
            "Miksi anorektikko meni rautakauppaan? — Ostamaan listoja.",
            "Mikä on metsän pelätyin eläin? — Karju.",
            "Mitä eroa on krokotiilillä ja alligaattorilla? — Toinen tulee aikaisemmin ja toinen vähän myöhemmin.",
            "Miksi kissa istuu tietokoneen päällä? — Se haluaa pitää hiirestä huolta.",
            "Mitä hämähäkki tekee netissä? — Kutoo kotisivuja.",
            "Miksi polkupyörä ei pysy pystyssä yksinään? — Se on pyörällä päästään.",
            "Mikä on musta, valkoinen ja punainen kaikkialla? — Seepra blenderissä.",
            "Miksi blondi ottaa oven mukaan pakkaseen? — Jotta voi sulkea sen perässään.",
            "Mitä kuuluu? — Oikein hyvää, kiitos kysymämästä!",
            "Miksi taivaalla lentävät linnut lentävät etelään talvella? — Koska kävely olisi liian pitkä matka."
        ]
        await interaction.response.send_message(f"🗣️ 🥁 *{random.choice(vitsit)}*")

    @app_commands.command(name="energia", description="⚡ Tarjoa piristysruiske itsellesi tai kaverille")
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def energy(self, interaction: discord.Interaction, kayttaja: discord.Member = None):
        juomat = ["kuumaa kahvia ☕", "jääkylmää energiajuomaa ⚡", "tuorepuristettua mehua 🧃", "kofeiinitabletin ja lasin vettä 💊"]
        valittu_juoma = random.choice(juomat)
        
        if kayttaja and kayttaja.id != interaction.user.id:
            viesti = f"⚡ {interaction.user.mention} tarjosi käyttäjälle {kayttaja.mention} virkistävää **{valittu_juoma}**! Sydän alkoi heti pumpata tuhatta ja sataa."
        else:
            viesti = f"⚡ {interaction.user.mention} nappasi itselleen **{valittu_juoma}**! Lisätehot aktivoituu nyt."
            
        await interaction.response.send_message(viesti)

    # ==========================================
    # RAJOITETUT KOMENNOT (Vain omalla palvelimellasi)
    # ==========================================

    @app_commands.command(name="palvelin_info", description="📊 Näytä palvelimen tiedot")
    @app_commands.guilds(OMA_PALVELIN)
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def server_info(self, interaction: discord.Interaction):
        guild = interaction.guild
        if not guild: return
        embed = discord.Embed(title=f"📊 Palvelimen Info: {guild.name}", color=0x2d55ff)
        embed.add_field(name="Jäseniä", value=guild.member_count)
        embed.add_field(name="Luotu", value=guild.created_at.strftime("%d.%m.%Y"))
        embed.add_field(name="Omistaja", value=guild.owner.mention if guild.owner else "Ei tiedossa")
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="kasipallo", description="🎱 Kysy taikapallolta")
    @app_commands.guilds(OMA_PALVELIN)
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def magic_8ball(self, interaction: discord.Interaction, kysymys: str):
        vastaukset = ["Ehdottomasti", "Ei todellakaan", "Ehkä", "Kysy myöhemmin uudelleen", "Kyllä", "Ei", "Siltä näyttää", "Älä luota siihen"]
        await interaction.response.send_message(f"🎱 **Kysymys:** {kysymys}\n💬 **Vastaus:** {random.choice(vastaukset)}")

    @app_commands.command(name="läpsäise", description="👋 Läpsäise käyttäjää")
    @app_commands.guilds(OMA_PALVELIN)
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def slap(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"👋 {interaction.user.mention} läpsäisi käyttäjää {kayttaja.mention}!")

async def setup(bot):
    await bot.add_cog(Viihde(bot))