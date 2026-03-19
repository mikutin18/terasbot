import discord
from discord import app_commands
from discord.ext import commands
import random
import io
from PIL import Image, ImageDraw

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vankila", description="🚓 Laita käyttäjä OIKEAAN virtuaalivankilaan")
    async def vankila(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.defer() # Kuvankäsittely vie hetken, joten defer on tärkeä

        # 1. Haetaan käyttäjän avatar tavuina (bytes)
        avatar_asset = kayttaja.display_avatar.with_format("png").with_size(512)
        avatar_data = await avatar_asset.read()
        
        # 2. Avataan kuva Pillow-kirjastolla
        with Image.open(io.BytesIO(avatar_data)) as img:
            img = img.convert("RGBA")
            width, height = img.size
            
            # 3. Piirretään kalterit kuvan päälle
            draw = ImageDraw.Draw(img)
            bar_width = width // 10
            bar_color = (40, 40, 40, 255) # Tummanharmaa
            
            for x in range(0, width, bar_width * 2):
                draw.rectangle([x, 0, x + bar_width, height], fill=bar_color)
            
            # 4. Tallennetaan lopputulos muistiin
            out_buffer = io.BytesIO()
            img.save(out_buffer, format="PNG")
            out_buffer.seek(0)
            
            # 5. Lähetetään tiedostona
            tiedosto = discord.File(fp=out_buffer, filename="vankila.png")
            
            embed = discord.Embed(
                title="🚓 Häkki heilahti!", 
                description=f"{kayttaja.mention} joutui kaltereiden taakse!", 
                color=0x2b2d31
            )
            embed.set_image(url="attachment://vankila.png")
            
            await interaction.followup.send(embed=embed, file=tiedosto)

    @app_commands.command(name="wanted", description="📜 Tee käyttäjästä etsintäkuulutus (sepia-efekti)")
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.defer()
        
        avatar_data = await kayttaja.display_avatar.with_format("png").read()
        
        with Image.open(io.BytesIO(avatar_data)) as img:
            img = img.convert("L") # Muutetaan mustavalkoiseksi (grayscale)
            img = img.convert("RGB")
            
            # Lisätään vanhanaikainen "sepia"-sävy
            width, height = img.size
            pixels = img.load()
            for y in range(height):
                for x in range(width):
                    r, g, b = pixels[x, y]
                    pixels[x, y] = (int(r * 1.2), int(g * 1.0), int(b * 0.8))

            out_buffer = io.BytesIO()
            img.save(out_buffer, format="PNG")
            out_buffer.seek(0)
            
            tiedosto = discord.File(fp=out_buffer, filename="wanted.png")
            palkkio = random.randint(100000, 5000000)
            
            embed = discord.Embed(
                title="📜 WANTED", 
                description=f"**{kayttaja.display_name}**\nPalkkio: **{palkkio:,} €**".replace(",", " "), 
                color=0x8b4513
            )
            embed.set_image(url="attachment://wanted.png")
            await interaction.
