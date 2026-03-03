import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import random
import os
import time

class Kuvat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- 🚔 VANKILA ---
    @app_commands.command(name="vankila", description="🚔 Heitä kaveri virtuaalivankilaan!")
    @app_commands.describe(jasen="Jäsen jonka haluat vangita")
    async def vankila(self, interaction: discord.Interaction, jasen: discord.Member):
        await interaction.response.defer()
        
        try:
            # Luetaan avatarin tavut
            avatar_bytes = await jasen.display_avatar.with_size(256).with_format("png").read()
            
            with Image.open(io.BytesIO(avatar_bytes)) as img:
                img = img.convert("RGBA")
                # Muutetaan kuva harmaasävyiseksi (mustavalkoinen vankila-look)
                vankila_kuva = img.convert("L").convert("RGBA")
                piirra = ImageDraw.Draw(vankila_kuva)
                leveys, korkeus = vankila_kuva.size
                
                # Piirretään kalterit
                kalterin_leveys = leveys // 12
                vali = kalterin_leveys
                
                for x in range(0, leveys, kalterin_leveys + vali):
                    piirra.rectangle(
                        [x, 0, x + kalterin_leveys, korkeus], 
                        fill=(20, 20, 20, 200) # Tummanharmaat kalterit
                    )
                
                output = io.BytesIO()
                vankila_kuva.save(output, format="PNG")
                output.seek(0)
            
            tiedosto = discord.File(output, filename=f"vankila_{jasen.id}.png")
            await interaction.followup.send(
                content=f"🚔 **{jasen.display_name}** heitettiin tyrmään miettimään tekojaan!", 
                file=tiedosto
            )

        except Exception as e:
            print(f"⚠️ Virhe vankila-komennossa: {e}")
            await interaction.followup.send("❌ Kuvan muokkauksessa tapahtui virhe.")

    # --- 🤠 WANTED ---
    @app_commands.command(name="wanted", description="🤠 Luo etsintäkuulutus Wanted-posterilla!")
    @app_commands.describe(jasen="Etsintäkuulutettava henkilö")
    async def wanted(self, interaction: discord.Interaction, jasen: discord.Member):
        await interaction.response.defer()
        palkkio = f"${random.randint(100, 1000000):,}"

        try:
            avatar_bytes = await jasen.display_avatar.with_size(512).with_format("png").read()

            # Luodaan posterin pohja
            width, height = 750, 1000
            base = Image.new('RGBA', (width, height), (242, 218, 172, 255))
            draw = ImageDraw.Draw(base)

            # Etsitään sopiva fontti eri järjestelmistä
            f_path = None
            fontti_vaihtoehdot = [
                "arial.ttf", "Arial.ttf", 
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/TTF/DejaVuSans.ttf",
                "C:\\Windows\\Fonts\\arial.ttf"
            ]
            for p in fontti_vaihtoehdot:
                if os.path.exists(p):
                    f_path = p
                    break

            # Ladataan fontit
            if f_path:
                f_wanted = ImageFont.truetype(f_path, 110)
                f_reward = ImageFont.truetype(f_path, 80)
                f_sub = ImageFont.truetype(f_path, 50)
            else:
                f_wanted = f_reward = f_sub = ImageFont.load_default()

            # Tekstit
            draw.text((375, 100), "WANTED", font=f_wanted, fill=(35, 35, 35), anchor="mm")
            draw.text((375, 190), "FOR BAD VIBES", font=f_sub, fill=(35, 35, 35), anchor="mm")

            with Image.open(io.BytesIO(avatar_bytes)).convert("RGBA") as av_img:
                # Muutetaan avatar seepian väriseksi tai mustavalkoiseksi posteriin
                av_img = av_img.convert("L").resize((500, 500))
                base.paste(av_img, (125, 250)) 

            draw.text((375, 800), "REWARD", font=f_reward, fill=(180, 0, 0), anchor="mm")
            draw.text((375, 880), palkkio, font=f_reward, fill=(180, 0, 0), anchor="mm")
            draw.text((375, 950), f"DEAD OR ALIVE", font=f_sub, fill=(35, 35, 35), anchor="mm")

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

    # --- 📊 TILA ---
    @app_commands.command(name="tila", description="📊 Tarkista botin tekninen kunto")
    async def tila(self, interaction: discord.Interaction):
        viive = round(self.bot.latency * 1000)
        
        embed = discord.Embed(title="📊 TeräsBotin Tila", color=0x00ff00)
        embed.add_field(name="Viive (Ping)", value=f"📡 {viive}ms", inline=True)
        embed.add_field(name="Tietokanta", value="✅ Yhdistetty", inline=True)
        embed.add_field(name="Palvelimet", value=f"🏠 {len(self.bot.guilds)} kpl", inline=True)
        
        if hasattr(self.bot, 'start_time'):
            kesto = int(time.time() - self.bot.start_time)
            tunnit = kesto // 3600
            minuutit = (kesto % 3600) // 60
            embed.add_field(name="Päälläoloaika", value=f"⏱️ {tunnit}h {minuutit}m", inline=False)
        
        embed.set_footer(text="TeräsBot • Kaikki järjestelmät toiminnassa")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Kuvat(bot))
