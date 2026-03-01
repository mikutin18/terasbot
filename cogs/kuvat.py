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
        # Kerrotaan Discordille, että prosessissa kestää hetki
        await interaction.response.defer()
        
        try:
            # Ladataan avatar. Jos käyttäjällä ei ole avataria, käytetään oletusta.
            avatar_url = jasen.display_avatar.with_size(256).with_format("png")
            kuva_bytes = await avatar_url.read()
            
            # Avataan ja muokataan kuvaa
            with Image.open(io.BytesIO(kuva_bytes)) as img:
                img = img.convert("RGBA")
                
                # Muutetaan mustavalkoiseksi (grayscale) ja takaisin RGBA-tilaan piirtoa varten
                vankila_kuva = img.convert("L").convert("RGBA")
                
                # Luodaan piirtoalusta
                piirra = ImageDraw.Draw(vankila_kuva)
                leveys, korkeus = vankila_kuva.size
                
                # Piirretään kalterit (tummanharmaat pystyviivat)
                kalterin_leveys = leveys // 15
                vali = kalterin_leveys * 2
                
                for x in range(0, leveys, kalterin_leveys + vali):
                    piirra.rectangle(
                        [x, 0, x + kalterin_leveys, korkeus], 
                        fill=(30, 30, 30, 220) # Hieman läpinäkyvä harmaa
                    )
                
                # Tallennetaan lopputulos muistiin
                output = io.BytesIO()
                vankila_kuva.save(output, format="PNG")
                output.seek(0)
            
            # Lähetetään tiedosto
            tiedosto = discord.File(output, filename=f"vankila_{jasen.id}.png")
            await interaction.followup.send(
                content=f"🚔 **{jasen.display_name}** heitettiin tyrmään miettimään tekojaan!", 
                file=tiedosto
            )
            
        except Exception as e:
            print(f"Virhe vankila-komennossa: {e}")
            await interaction.followup.send("❌ Kuvan muokkauksessa tapahtui virhe. Yritä myöhemmin uudelleen.")

async def setup(bot):
    await bot.add_cog(Kuvat(bot))
