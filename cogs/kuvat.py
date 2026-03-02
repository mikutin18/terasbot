import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import random
import os

class Kuvat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- 🚔 VANKILA (timeout/rangaistus) ---
    @app_commands.command(name="vankila", description="🚔 Heitä kaveri virtuaalivankilaan (muokkaa profiilikuvaa)!")
    async def vankila(self, interaction: discord.Interaction, jasen: discord.Member):
        # Kerrotaan Discordille, että prosessissa kestää hetki
        await interaction.response.defer()
        
        try:
            # Ladataan avatar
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
            # Muisti vapautuu automaattisesti 'with' -lohkon ja tiedoston lähetyksen jälkeen

        except Exception as e:
            print(f"⚠️ Virhe vankila-komennossa: {e}")
            await interaction.followup.send("❌ Kuvan muokkauksessa tapahtui virhe. Yritä myöhemmin uudelleen.")

    # --- 🤠 WANTED (etsintäkuulutus) ---
    @app_commands.command(name="wanted", description="🤠 Luo etsintäkuulutus Wanted-posterilla!")
    async def wanted(self, interaction: discord.Interaction, jasen: discord.Member):
        # Kerrotaan Discordille, että prosessissa kestää hetki
        await interaction.response.defer()

        # Sattumanvarainen palkkio
        palkkio = f"${random.randint(100, 1000000):,}"

        try:
            # Ladataan avatar
            avatar_url = jasen.display_avatar.with_size(512).with_format("png")
            kuva_bytes = await avatar_url.read()

            # --- Piirustus ---
            # Luodaan pohja (perinteinen Wanted-posterin ruskea)
             width, height = 750, 1000
             base = Image.new('RGBA', (width, height), (242, 218, 172, 255))
             draw = ImageDraw.Draw(base)

            # Fonttien haku järjestelmästä
            f_path = next((p for p in ["ARIAL.TTF", "arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if os.path.exists(p)), None)
            f_wanted = ImageFont.truetype(f_path, 110) if f_path else ImageFont.load_default()
            f_name = ImageFont.truetype(f_path, 75) if f_path else ImageFont.load_default()
            f_reward = ImageFont.truetype(f_path, 80) if f_path else ImageFont.load_default()
            f_sub = ImageFont.truetype(f_path, 50) if f_path else ImageFont.load_default()

            # Tekstit
            draw.text((375, 100), "WANTED", font=f_wanted, fill=(35, 35, 35), anchor="mm")
            draw.text((375, 190), "FOR REPEATED BAN EVASION", font=f_sub, fill=(35, 35, 35), anchor="mm")

            # Avatarin muokkaus (mustavalkoinen ja sijoitus)
            with Image.open(io.BytesIO(kuva_bytes)).convert("RGBA") as av_img:
                av_img = av_img.convert("L").resize((500, 500))
                # Sijoitetaan avatar keskelle
                base.paste(av_img, (125, 250)) 

            # Palkkio ja Nimi
            draw.text((375, 800), "REWARD", font=f_reward, fill=(180, 0, 0), anchor="mm")
            draw.text((375, 880), palkkio, font=f_reward, fill=(180, 0, 0), anchor="mm")
            draw.text((375, 950), f"DEAD OR ALIVE", font=f_sub, fill=(35, 35, 35), anchor="mm")

            # Tallennetaan lopputulos muistiin
            output = io.BytesIO()
            base.save(output, format="PNG")
            output.seek(0)

            # Lähetetään tiedosto
            tiedosto = discord.File(output, filename=f"wanted_{jasen.id}.png")
            await interaction.followup.send(
                content=f"🤠 **{interaction.user.display_name}** etsintäkuulutti käyttäjän **{jasen.display_name}**!", 
                file=tiedosto
            )
            # Muisti vapautuu automaattisesti lohkon jälkeen

        except Exception as e:
            print(f"⚠️ Virhe wanted-komennossa: {e}")
            await interaction.followup.send("❌ Wanted-posterin luonnissa tapahtui virhe. Yritä myöhemmin uudelleen.")

async def setup(bot):
    await bot.add_cog(Kuvat(bot))
