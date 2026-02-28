import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Laukeaa automaattisesti kun uusi jäsen liittyy"""
        await self.send_welcome_message(member)

    @app_commands.command(name="testaa_tervetuloa", description="Testaa tervetuloilmoitusta")
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        """Komenton jolla voit testata ilmoitusta itseesi"""
        await interaction.response.send_message("Testataan tervetuloilmoitusta...", ephemeral=True)
        await self.send_welcome_message(interaction.user)

    async def send_welcome_message(self, member):
        # 1. Haetaan asetukset tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        
        if not config or "welcome_channel_id" not in config:
            return

        channel_id = int(config["welcome_channel_id"])
        kanava = member.guild.get_channel(channel_id)
        
        if not kanava:
            return

        try:
            # 2. Luodaan pohja (1000x400)
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # 3. Fonttien lataus - PAKOTETTU KOKO
            # Pillow 10+ sallii koon määrittämisen oletusfontille
            try:
                # Kokeillaan ensin ttf-tiedostoa
                font_iso = ImageFont.truetype("arial.ttf", 60)
                font_nimi = ImageFont.truetype("arial.ttf", 85)
                font_pieni = ImageFont.truetype("arial.ttf", 35)
            except:
                # JOS ARIIALIA EI LÖYDY: Käytetään skaalattua oletusfonttia
                font_iso = ImageFont.load_default(size=60)
                font_nimi = ImageFont.load_default(size=85)
                font_pieni = ImageFont.load_default(size=35)

            # Koristeellinen sininen sivupalkki
            draw.rectangle([0, 0, 40, height], fill=(45, 85, 255, 255))

            # 4. Profiilikuva
            avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            avatar_img = avatar_img.resize((240, 240))

            mask = Image.new("L", avatar_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 240, 240), fill=255)
            
            base.paste(avatar_img, (80, 80), mask=mask)

            # 5. Tekstit oikeille paikoilleen isolla
            # "TERVETULOA" sinisellä
            draw.text((360, 90), "TERVETULOA", font=font_iso, fill=(45, 85, 255, 255))
            
            # Käyttäjänimi valkoisella (isoin)
            # Katkaistaan nimi jos se on liian pitkä, ettei se mene kuvan yli
            display_name = member.name.upper()
            if len(display_name) > 14:
                display_name = display_name[:11] + "..."
            draw.text((360, 160), display_name, font=font_nimi, fill="white")
            
            # "OSAKSI TERÄSTUPAA!" harmaalla
            draw.text((360, 270), "OSAKSI TERÄSTUPAA!", font=font_pieni, fill="gray")

            # 6. Lähetys
            output = io.BytesIO()
            base.save(output, format="PNG")
            output.seek(0)
            
            tiedosto = discord.File(output, filename="tervehdys.png")
            embed = discord.Embed(
                title=f"👋 Tervetuloa kotiin, {member.display_name}!",
                description=f"Hienoa saada sinut osaksi yhteisöämme!",
                color=0x2d55ff
            )
            embed.set_image(url="attachment://tervehdys.png")
            
            await kanava.send(file=tiedosto, embed=embed)

        except Exception as e:
            print(f"VIRHE: {e}")
            await kanava.send(f"👋 Tervetuloa {member.mention}!")

        # Automaattinen rooli
        if "member_role_id" in config:
            rooli = member.guild.get_role(int(config["member_role_id"]))
            if rooli:
                try:
                    await member.add_roles(rooli)
                except:
                    pass

async def setup(bot):
    await bot.add_cog(Welcome(bot))import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Laukeaa automaattisesti kun uusi jäsen liittyy"""
        await self.send_welcome_message(member)

    @app_commands.command(name="testaa_tervetuloa", description="Testaa tervetuloilmoitusta")
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        """Komenton jolla voit testata ilmoitusta itseesi"""
        await interaction.response.send_message("Testataan tervetuloilmoitusta...", ephemeral=True)
        await self.send_welcome_message(interaction.user)

    async def send_welcome_message(self, member):
        # 1. Haetaan konfiguraatio tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        
        if not config or "welcome_channel_id" not in config:
            print(f"DEBUG: Tervetulokanavaa ei ole asetettu palvelimelle {member.guild.name}")
            return

        # Varmistetaan että ID on int
        channel_id = int(config["welcome_channel_id"])
        kanava = member.guild.get_channel(channel_id)
        
        if not kanava:
            return

        try:
            # 2. Luodaan kuva (1000x400)
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # Fonttien hallinta (Skaalataan oletusfonttia jos tiedostoa ei löydy)
            try:
                # Kokeillaan ensin ttf-tiedostoja
                font_iso = ImageFont.truetype("arial.ttf", 60)
                font_nimi = ImageFont.truetype("arial.ttf", 85)
                font_pieni = ImageFont.truetype("arial.ttf", 40)
            except Exception:
                # Jos ttf-tiedostoa ei ole, käytetään Pillow 10+ koko-ominaisuutta
                font_iso = ImageFont.load_default(size=60)
                font_nimi = ImageFont.load_default(size=85)
                font_pieni = ImageFont.load_default(size=40)

            # Koristeellinen sininen sivupalkki
            draw.rectangle([0, 0, 40, height], fill=(45, 85, 255, 255))

            # 3. Haetaan ja pyöristetään profiilikuva
            avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            avatar_img = avatar_img.resize((240, 240))

            mask = Image.new("L", avatar_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 240, 240), fill=255)
            
            base.paste(avatar_img, (80, 80), mask=mask)

            # 4. Kirjoitetaan tekstit
            # Otsikko
            draw.text((360, 80), "TERVETULOA", font=font_iso, fill=(45, 85, 255, 255))
            # Käyttäjänimi (Lyhennetään jos liian pitkä)
            name_text = member.name.upper()
            if len(name_text) > 15: name_text = name_text[:12] + "..."
            draw.text((360, 160), name_text, font=font_nimi, fill="white")
            # Tervetuloteksti
            draw.text((360, 270), "OSAKSI TERÄSTUPAA!", font=font_pieni, fill="gray")

            # 5. Valmistellaan ja lähetetään tiedosto
            output = io.BytesIO()
            base.save(output, format="PNG")
            output.seek(0)
            
            tiedosto = discord.File(output, filename="tervehdys.png")
            embed = discord.Embed(
                title=f"👋 Tervetuloa kotiin, {member.display_name}!",
                description=f"Hienoa saada sinut osaksi yhteisöämme!",
                color=0x2d55ff
            )
            embed.set_image(url="attachment://tervehdys.png")
            
            await kanava.send(file=tiedosto, embed=embed)

        except Exception as e:
            print(f"VIRHE TERVETULOKUVASSA: {e}")
            await kanava.send(f"👋 Tervetuloa {member.mention}! (Kuvan luonti epäonnistui, mutta tervetuloa silti!)")

        # 6. Automaattinen rooli (jos konfiguroitu)
        if "member_role_id" in config:
            rooli_id = int(config["member_role_id"])
            rooli = member.guild.get_role(rooli_id)
            if rooli:
                try:
                    await member.add_roles(rooli)
                except discord.Forbidden:
                    print(f"DEBUG: Botilla ei ole oikeuksia antaa roolia palvelimella {member.guild.name}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))

