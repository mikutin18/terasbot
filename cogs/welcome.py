import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import os

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Laukeaa automaattisesti kun uusi jäsen liittyy"""
        await self.send_welcome_message(member)

    @app_commands.command(name="testaa_tervetuloa", description="Testaa tervetuloilmoitusta")
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        """Testikomento tervetuloilmoitukselle"""
        await interaction.response.defer(ephemeral=True)
        try:
            await self.send_welcome_message(interaction.user)
            await interaction.followup.send("✅ Tervetuloilmoitus lähetetty onnistuneesti!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe tapahtui: {e}")

    async def send_welcome_message(self, member):
        # 1. Haetaan asetukset tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        
        if not config or "welcome_channel_id" not in config:
            return

        kanava = member.guild.get_channel(int(config["welcome_channel_id"]))
        if not kanava:
            return

        try:
            # 2. Luodaan kuva
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # 3. Fontit (Käytetään ARIAL.TTF tiedostoa)
            font_file = "ARIAL.TTF" if os.path.exists("ARIAL.TTF") else "arial.ttf"
            
            try:
                # Säädetty kokoja sirommiksi (40, 60, 26)
                font_iso = ImageFont.truetype(font_file, 40)
                font_nimi = ImageFont.truetype(font_file, 60)
                font_pieni = ImageFont.truetype(font_file, 26)
            except:
                font_iso = ImageFont.load_default(size=40)
                font_nimi = ImageFont.load_default(size=60)
                font_pieni = ImageFont.load_default(size=26)

            # Sivupalkki
            draw.rectangle([0, 0, 30, height], fill=(45, 85, 255, 255))

            # 4. Profiilikuva
            avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            avatar_img = avatar_img.resize((240, 240))

            mask = Image.new("L", avatar_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 240, 240), fill=255)
            base.paste(avatar_img, (80, 80), mask=mask)

            # 5. Tekstivarjo-funktio
            def draw_shadowed_text(pos, text, font, color):
                draw.text((pos[0]+2, pos[1]+2), text, font=font, fill=(0,0,0,180))
                draw.text(pos, text, font=font, fill=color)

            # Sijoitetaan tekstit
            draw_shadowed_text((380, 115), "TERVETULOA", font_iso, (45, 85, 255, 255))
            
            name_text = member.name.upper()
            if len(name_text) > 18: name_text = name_text[:15] + ".."
            draw_shadowed_text((380, 175), name_text, font_nimi, "white")
            
            draw_shadowed_text((380, 265), "OSAKSI TERÄSTUPAA!", font_pieni, "gray")

            # 6. Lähetys
            output = io.BytesIO()
            base.save(output, format="PNG")
            output.seek(0)
            
            await kanava.send(
                file=discord.File(output, filename="tervehdys.png"),
                embed=discord.Embed(
                    title=f"👋 Tervetuloa kotiin, {member.display_name}!",
                    description="Hienoa saada sinut osaksi yhteisöämme!",
                    color=0x2d55ff
                ).set_image(url="attachment://tervehdys.png")
            )

        except Exception as e:
            print(f"Virhe: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import os

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Laukeaa automaattisesti kun uusi jäsen liittyy"""
        await self.send_welcome_message(member)

    @app_commands.command(name="testaa_tervetuloa", description="Testaa tervetuloilmoitusta")
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        """Testikomento, joka varmistaa että kaikki toimii"""
        await interaction.response.defer(ephemeral=True)
        try:
            await self.send_welcome_message(interaction.user)
            await interaction.followup.send("✅ Tervetuloilmoitus lähetetty onnistuneesti!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe tapahtui: {e}")

    async def send_welcome_message(self, member):
        # 1. Haetaan asetukset tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        
        if not config or "welcome_channel_id" not in config:
            return

        kanava = member.guild.get_channel(int(config["welcome_channel_id"]))
        if not kanava:
            return

        try:
            # 2. Luodaan kuva
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # 3. Fontit (Käytetään ARIAL.TTF tiedostoa sopivilla kooilla)
            font_file = "ARIAL.TTF" if os.path.exists("ARIAL.TTF") else "arial.ttf"
            
            try:
                # Säädetty kokoja sirommiksi
                font_iso = ImageFont.truetype(font_file, 40)
                font_nimi = ImageFont.truetype(font_file, 60)
                font_pieni = ImageFont.truetype(font_file, 26)
            except:
                font_iso = ImageFont.load_default(size=40)
                font_nimi = ImageFont.load_default(size=60)
                font_pieni = ImageFont.load_default(size=26)

            # Sivupalkki
            draw.rectangle([0, 0, 30, height], fill=(45, 85, 255, 255))

            # 4. Profiilikuva
            avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            avatar_img = avatar_img.resize((240, 240))

            mask = Image.new("L", avatar_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 240, 240), fill=255)
            base.paste(avatar_img, (80, 80), mask=mask)

            # 5. Tekstivarjo-funktio luettavuuden parantamiseksi
            def draw_shadowed_text(pos, text, font, color):
                # Piirretään varjo 2 pikselin päähän
                draw.text((pos[0]+2, pos[1]+2), text, font=font, fill=(0,0,0,180))
                # Piirretään varsinainen teksti
                draw.text(pos, text, font=font, fill=color)

            # Sijoitetaan tekstit tasapainoisesti
            draw_shadowed_text((380, 115), "TERVETULOA", font_iso, (45, 85, 255, 255))
            
            name_text = member.name.upper()
            if len(name_text) > 18: name_text = name_text[:15] + ".."
            draw_shadowed_text((380, 175), name_text, font_nimi, "white")
            
            draw_shadowed_text((380, 265), "OSAKSI TERÄSTUPAA!", font_pieni, "gray")

            # 6. Lähetys
            output = io.BytesIO()
            base.save(output, format="PNG")
            output.seek(0)
            
            tiedosto = discord.File(output, filename="tervehdys.png")
            embed = discord.Embed(
                title=f"👋 Tervetuloa kotiin, {member.display_name}!",
                description="Hienoa saada sinut osaksi yhteisöämme!",
                color=0x2d55ff
            )
            embed.set_image(url="attachment://tervehdys.png")
            
            await kanava.send(file=tiedosto, embed=embed)

        except Exception as e:
            print(f"Virhe tervetulokuvassa: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))import discord
from discord.ext import commands
from discord import app_commands # TÄMÄ ON TÄRKEÄ SLASH-KOMENNOILLE
from PIL import Image, ImageDraw, ImageFont
import io
import os

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Laukeaa automaattisesti kun uusi jäsen liittyy"""
        await self.send_welcome_message(member)

    # TÄMÄ ON SE KOMENTO JOKA PUUTTUI TAI EI NÄKYNYT
    @app_commands.command(name="testaa_tervetuloa", description="Testaa tervetuloilmoitusta")
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            await self.send_welcome_message(interaction.user)
            await interaction.followup.send("✅ Tervetuloilmoitus lähetetty!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

    async def send_welcome_message(self, member):
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if not config or "welcome_channel_id" not in config:
            return

        kanava = member.guild.get_channel(int(config["welcome_channel_id"]))
        if not kanava:
            return

        try:
            # Kuvan luonti
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # Fontit (Säädetty pienemmäksi ja sirommaksi)
            font_file = "ARIAL.TTF" if os.path.exists("ARIAL.TTF") else "arial.ttf"
            try:
                font_iso = ImageFont.truetype(font_file, 40)
                font_nimi = ImageFont.truetype(font_file, 65)
                font_pieni = ImageFont.truetype(font_file, 25)
            except:
                font_iso = ImageFont.load_default(size=40)
                font_nimi = ImageFont.load_default(size=65)
                font_pieni = ImageFont.load_default(size=25)

            # Ulkoasu
            draw.rectangle([0, 0, 30, height], fill=(45, 85, 255, 255))

            avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            avatar_img = avatar_img.resize((240, 240))

            mask = Image.new("L", avatar_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 240, 240), fill=255)
            base.paste(avatar_img, (80, 80), mask=mask)

            # Tekstien piirto varjolla
            def draw_shadowed_text(pos, text, font, color):
                draw.text((pos[0]+2, pos[1]+2), text, font=font, fill=(0,0,0,180))
                draw.text(pos, text, font=font, fill=color)

            draw_shadowed_text((380, 110), "TERVETULOA", font_iso, (45, 85, 255, 255))
            
            name_text = member.name.upper()
            if len(name_text) > 16: name_text = name_text[:14] + ".."
            draw_shadowed_text((380, 170), name_text, font_nimi, "white")
            
            draw_shadowed_text((380, 270), "OSAKSI TERÄSTUPAA!", font_pieni, "gray")

            output = io.BytesIO()
            base.save(output, format="PNG")
            output.seek(0)
            
            await kanava.send(
                file=discord.File(output, filename="tervehdys.png"),
                embed=discord.Embed(
                    title=f"👋 Tervetuloa kotiin, {member.display_name}!",
                    color=0x2d55ff
                ).set_image(url="attachment://tervehdys.png")
            )

        except Exception as e:
            print(f"Virhe: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))


