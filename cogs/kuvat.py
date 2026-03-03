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
        self.font_url = "https://github.com/google/fonts/raw/main/apache/robotoslab/RobotoSlab%5Bwght%5D.ttf"
        self.font_path = "fontti.ttf"

    async def hanki_fontti(self):
        """Lataa fontin verkosta, jos sitä ei ole jo ladattu."""
        if not os.path.exists(self.font_path):
            try:
                vastaus = requests.get(self.font_url)
                if vastaus.status_code == 200:
                    with open(self.font_path, "wb") as f:
                        f.write(vastaus.content)
                    return self.font_path
            except Exception as e:
                print(f"⚠️ Fontin lataus epäonnistui: {e}")
        return self.font_path if os.path.exists(self.font_path) else None

    @app_commands.command(name="wanted", description="🤠 Luo etsintäkuulutus suurella tekstillä!")
    @app_commands.describe(jasen="Etsintäkuulutettava henkilö")
    async def wanted(self, interaction: discord.Interaction, jasen: discord.Member):
        await interaction.response.defer()
        palkkio = f"${random.randint(100, 1000000):,}"

        try:
            # Ladataan fontti tiedostoon (jos puuttuu)
            f_path = await self.hanki_fontti()
            avatar_bytes = await jasen.display_avatar.with_size(512).with_format("png").read()

            # Posterin pohja (750x1000)
            width, height = 750, 1000
            base = Image.new('RGBA', (width, height), (242, 218, 172, 255))
            draw = ImageDraw.Draw(base)

            # --- FONTTIEN ASETUS ---
            if f_path:
                f_wanted = ImageFont.truetype(f_path, 160)
                f_reward = ImageFont.truetype(f_path, 120)
                f_sub = ImageFont.truetype(f_path, 75)
            else:
                f_wanted = f_reward = f_sub = ImageFont.load_default()

            # --- TEKSTIEN PIIRTO ---
            # Ylätekstit
            draw.text((375, 120), "WANTED", font=f_wanted, fill=(35, 35, 35), anchor="mm")
            draw.text((375, 240), "FOR BAD VIBES", font=f_sub, fill=(35, 35, 35), anchor="mm")

            # Avatar (Suurempi ja keskitetty)
            with Image.open(io.BytesIO(avatar_bytes)).convert("RGBA") as av_img:
                av_img = av_img.convert("L").resize((540, 540))
                base.paste(av_img, (105, 300))

            # Alatekstit (REWARD + Summa + Tila)
            draw.text((375, 875), "REWARD", font=f_sub, fill=(180, 0, 0), anchor="mm")
            draw.text((375, 940), palkkio, font=f_reward, fill=(180, 0, 0), anchor="mm")
            draw.text((375, 985), "DEAD OR ALIVE", font=f_sub, fill=(35, 35, 35), anchor="mm")

            output = io.BytesIO()
            base.save(output, format="PNG")
            output.seek(0)

            tiedosto = discord.File(output, filename=f"wanted_{jasen.id}.png")
            await interaction.followup.send(
                content=f"🤠 **{interaction.user.display_name}** etsintäkuulutti käyttäjän **{jasen.display_name}**!", 
                file=tiedosto
            )

        except Exception as e:
            print(f"⚠️ Virhe wanted-komennossa: {e}")
            await interaction.followup.send("❌ Wanted-posterin luonnissa tapahtui virhe.")

async def setup(bot):
    await bot.add_cog(Kuvat(bot))
