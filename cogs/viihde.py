import discord
from discord import app_commands
from discord.ext import commands
import random
import io
from PIL import Image, ImageDraw, ImageOps

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vankila", description="🚓 Laita käyttäjä virtuaalivankilaan")
    async def vankila(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.defer() 

        # 1. Haetaan avatar
        avatar_data = await kayttaja.display_avatar.with_format("png").with_size(512).read()
        
        # 2. Käsitellään kuva
        with Image.open(io.BytesIO(avatar_data)) as img:
            img = img.convert("RGBA")
            width, height = img.size
            
            # Piirretään kalterit
            draw = ImageDraw.Draw(img)
            bar_width = width // 10
            bar_color = (30, 30, 30, 220) # Läpinäkyvä tumma harmaa
            
            for x in range(0, width, bar_width * 2):
                draw.rectangle([x, 0, x + bar_width, height], fill=bar_color)
            
            # Tallennus muistiin
            out_buffer = io.BytesIO()
            img.save(out_buffer, format="PNG")
            out_buffer.seek(0)
            
            tiedosto = discord.File(fp=out_buffer, filename="vankila.png")
            
            embed = discord.Embed(
                title="🚓 Häkki heilahti!", 
                description=f"Oikeus on puhunut: {kayttaja.mention} joutui telkien taakse!", 
                color=0x2b2d31
            )
            embed.set_image(url="attachment://vankila.png")
            
            await interaction.followup.send(embed=embed, file=tiedosto)

    @app_commands.command(name="wanted", description="📜 Tee käyttäjästä etsintäkuulutus")
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.defer()
        
        avatar_data = await kayttaja.display_avatar.with_format("png").with_size(512).read()
        
        with Image.open(io.BytesIO(avatar_data)) as img:
            # Muutetaan harmaasävyksi
            grayscale = ImageOps.grayscale(img)
            # Lisätään hienovarainen sepia-sävy värittämällä harmaasävykuva
            wanted_img = ImageOps.colorize(grayscale, black="#3d2616", white="#f4e4bc")
            
            out_buffer = io.BytesIO()
            wanted_img.save(out_buffer, format="PNG")
            out_buffer.seek(0)
            
            tiedosto = discord.File(fp=out_buffer, filename="wanted.png")
            palkkio = random.randint(50000, 1000000)
            
            embed = discord.Embed(
                title="📜 ETSINTÄKUULUTETTU", 
                description=f"### {kayttaja.display_name}\nLöytyipä hän elävänä tai kuolleena!\n\nPalkkio: **{palkkio:,} €**".replace(",", " "), 
                color=0x8b4513
            )
            embed.set_image(url="attachment://wanted.png")
            embed.set_footer(text="Etsi lähin palkkionmetsästäjä!")
            
            await interaction.followup.send(embed=embed, file=tiedosto)

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa (1-6)")
    async def noppa(self, interaction: discord.Interaction):
        tulos = random.randint(1, 6)
        emojit = {1: "1️⃣", 2: "2️⃣", 3: "3️⃣", 4: "4️⃣", 5: "5️⃣", 6: "6️⃣"}
        
        await interaction.response.send_message(f"🎲 Heitit noppaa... ja sait **{emojit[tulos]}**!")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
