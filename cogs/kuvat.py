import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageOps
import io

class Kuvat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="wanted", description="🤠 Luo etsintäkuulutus!")
    async def wanted(self, interaction: discord.Interaction, jasen: discord.Member):
        # (Wanted-koodi tässä...)
        await interaction.response.send_message("Wanted-poster luotu!")

    @app_commands.command(name="vankila", description="⚖️ Joutuuko joku telkien taakse?")
    async def vankila(self, interaction: discord.Interaction, jasen: discord.Member):
        await interaction.response.defer()
        
        # Haetaan avatar
        avatar_bytes = await jasen.display_avatar.with_format("png").read()
        
        with Image.open(io.BytesIO(avatar_bytes)).convert("RGBA") as av:
            # Tehdään kuvasta mustavalkoinen vankilatyyliin
            av = ImageOps.grayscale(av).resize((500, 500))
            
            # Lisätään kalterit (tämä on yksinkertaistettu esimerkki)
            draw = ImageDraw.Draw(av)
            for x in range(0, 500, 50):
                draw.line([(x, 0), (x, 500)], fill=0, width=15)
            
            output = io.BytesIO()
            av.save(output, format="PNG")
            output.seek(0)
            
            await interaction.followup.send(
                content=f"⛓️ **{jasen.display_name}** on vangittu!",
                file=discord.File(output, filename="vankila.png")
            )

async def setup(bot):
    await bot.add_cog(Kuvat(bot))
