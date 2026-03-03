import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import random
import os
import requests

class Kuvat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käytetään Roboto Slab -fonttia, joka on paksu ja selkeä
        self.font_url = "https://github.com/google/fonts/raw/main/apache/robotoslab/RobotoSlab%5Bwght%5D.ttf"
        self.font_path = "fontti_suuri.ttf"

    async def hanki_fontti(self):
        if not os.path.exists(self.font_path):
            try:
                vastaus = requests.get(self.font_url)
                if vastaus.status_code == 200:
                    with open(self.font_path, "wb") as f:
                        f.write(vastaus.content)
            except Exception as e:
                print(f"⚠️ Fontin latausvirhe: {e}")
        return self.font_path if os.path.exists(self.font_path) else None

    @app_commands.command(name="wanted", description="🤠 Luo etsintäkuulutus todella suurilla teksteillä!")
    async def wanted(self, interaction: discord.Interaction, jasen: discord.Member):
        await interaction.response.defer()
        palkkio = f"${random.randint(100, 1000000):,}"
        f_path = await self.hanki_fontti()

        try:
            avatar_bytes = await jasen.display_avatar.with_size(512).with_format("png").read()
            
            # Posterin koko
            w, h = 1000, 1400 # Isompi pohja antaa teksteille tilaa
            base = Image.new('RGBA', (w, h), (242, 218, 172, 255))
            draw = ImageDraw.Draw(base)

            # --- MASSIIVISET FONTTIKOOT ---
            if f_path:
                f_otsikko = ImageFont.truetype(f_path, 180) # WANTED
                f_pieni = ImageFont.truetype(f_path, 80)   # FOR BAD VIBES
                f_palkkio = ImageFont.truetype(f_path, 140) # Summa
            else:
                f_otsikko = f_pieni = f_palkkio = ImageFont.load_default()

            # --- PIIRTÄMINEN ---
            # Yläosa
            draw.text((w//2, 150), "WANTED", font=f_otsikko, fill=(35, 35, 35), anchor="mm")
            draw.text((w//2, 280), "FOR BAD VIBES", font=f_pieni, fill=(35, 35, 35), anchor="mm")

            # Avatar (Keskellä ja isona)
            with Image.open(io.BytesIO(avatar_bytes)).convert("RGBA") as av_img:
                av_img = av_img.convert("L").resize((700, 700))
                base.paste(av_img, (150, 380))

            # Alaosa
            draw.text((w//2, 1150), "REWARD", font=f_pieni, fill=(180, 0, 0), anchor="mm")
            draw.text((w//2, 1260), palkkio, font=f_palkkio, fill=(180, 0, 0), anchor="mm")
            draw.text((w//2, 1350), "DEAD OR ALIVE", font=f_pieni, fill=(35, 35, 35), anchor="mm")

            output = io.BytesIO()
            base.save(output, format="PNG")
            output.seek(0)

            await interaction.followup.send(
                content=f"🤠 Etsintäkuulutus käyttäjästä **{jasen.display_name}** on julkaistu!",
                file=discord.File(output, filename="wanted.png")
            )

        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

async def setup(bot):
    await bot.add_cog(Kuvat(bot))
