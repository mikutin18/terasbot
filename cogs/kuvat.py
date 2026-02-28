import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw
import io

class Kuvat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vankila", description="🚔 Heitä kaveri virtuaalivankilaan (muokkaa profiilikuvaa)!")
    async def vankila(self, interaction: discord.Interaction, jasen: discord.Member):
        # Kerrotaan Discordille, että kuvankäsittelyssä saattaa kestää pari sekuntia
        await interaction.response.defer()
        
        try:
            # Ladataan kohteen profiilikuva muistiin (256x256 pikseliä)
            kuva_bytes = await jasen.display_avatar.replace(size=256, format="png").read()
            
            # Avataan kuva Pillow-kirjastolla
            with Image.open(io.BytesIO(kuva_bytes)) as img:
                img = img.convert("RGBA")
                
                # Tehdään kuvasta dramaattinen mustavalkoinen
                vankila_kuva = img.convert("L").convert("RGBA")
                
                # Piirretään vankilan kalterit
                piirra = ImageDraw.Draw(vankila_kuva)
                leveys, korkeus = vankila_kuva.size
                
                kalterin_leveys = leveys // 12
                # Piirretään pystysuoria kaltereita tasaisin välein
                for x in range(0, leveys, kalterin_leveys * 3):
                    piirra.rectangle([x, 0, x + kalterin_leveys, korkeus], fill=(40, 40, 40, 255))
                    
                # Tallennetaan valmis taideteos takaisin muistiin
                output = io.BytesIO()
                vankila_kuva.save(output, format="PNG")
                output.seek(0)
                
            # Lähetetään kuva chattiin!
            tiedosto = discord.File(output, filename="vankila.png")
            await interaction.followup.send(content=f"🚔 **{jasen.display_name}** heitettiin tyrmään miettimään tekojaan!", file=tiedosto)
            
        except Exception as e:
            await interaction.followup.send("❌ Kuvan muokkauksessa tapahtui virhe. Varmista, että käyttäjällä on profiilikuva!")

async def setup(bot):
    await bot.add_cog(Kuvat(bot))