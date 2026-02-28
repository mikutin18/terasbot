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
        """Komenton jolla voit testata ilmoitusta itseesi ilman virheitä"""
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
            
            # 3. Fontit (Käyttää ARIAL.TTF tiedostoa)
            font_file = "ARIAL.TTF" if os.path.exists("ARIAL.TTF") else "arial.ttf"
            
            try:
                font_iso = ImageFont.truetype(font_file, 45)   # Pienennetty (oli 50)
                font_nimi = ImageFont.truetype(font_file, 70)  # Pienennetty (oli 75)
                font_pieni = ImageFont.truetype(font_file, 28) # Pienennetty (oli 30)
            except:
                font_iso = ImageFont.load_default(size=45)
                font_nimi = ImageFont.load_default(size=70)
                font_pieni = ImageFont.load_default(size=28)

            # Sivupalkki
            draw.rectangle([0, 0, 35, height], fill=(45, 85, 255, 255))

            # 4. Profiilikuva
            avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            avatar_img = avatar_img.resize((240, 240))

            mask = Image.new("L", avatar_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 240, 240), fill=255)
            base.paste(avatar_img, (80, 80), mask=mask)

            # 5. Tekstit ja Varjot (Shadow)
            def draw_text_with_shadow(draw, position, text, font, fill, shadow_fill=(0, 0, 0, 150)):
                x, y = position
                # Piirretään pieni varjo 2 pikseliä sivuun
                draw.text((x + 2, y + 2), text, font=font, fill=shadow_fill)
                # Piirretään varsinainen teksti
                draw.text((x, y), text, font=font, fill=fill)

            # Sijoitetaan tekstit
            draw_text_with_shadow(draw, (380, 110), "TERVETULOA", font_iso, (45, 85, 255, 255))
            
            name_text = member.name.upper()
            if len(name_text) > 16: name_text = name_text[:14] + ".."
            draw_text_with_shadow(draw, (380, 170), name_text, font_nimi, "white")
            
            draw_text_with_shadow(draw, (380, 260), "OSAKSI TERÄSTUPAA!", font_pieni, "gray")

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
            await kanava.send(f"👋 Tervetuloa {member.mention}!")

        # 7. Automaattinen rooli
        if "member_role_id" in config:
            rooli_id = int(config["member_role_id"])
            rooli = member.guild.get_role(rooli_id)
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
import os

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        await self.send_welcome_message(member)

    @app_commands.command(name="testaa_tervetuloa", description="Testaa tervetuloilmoitusta")
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            await self.send_welcome_message(interaction.user)
            await interaction.followup.send("Tervetuloilmoitus lähetetty!")
        except Exception as e:
            await interaction.followup.send(f"Virhe tapahtui: {e}")

    async def send_welcome_message(self, member):
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if not config or "welcome_channel_id" not in config:
            return

        kanava = member.guild.get_channel(int(config["welcome_channel_id"]))
        if not kanava:
            return

        try:
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # Valitaan fonttitiedosto (GitHubissasi se on ARIAL.TTF)
            font_file = "ARIAL.TTF" if os.path.exists("ARIAL.TTF") else "arial.ttf"
            
            try:
                font_iso = ImageFont.truetype(font_file, 60)
                font_nimi = ImageFont.truetype(font_file, 100)
                font_pieni = ImageFont.truetype(font_file, 40)
            except:
                font_iso = ImageFont.load_default(size=60)
                font_nimi = ImageFont.load_default(size=100)
                font_pieni = ImageFont.load_default(size=40)

            draw.rectangle([0, 0, 40, height], fill=(45, 85, 255, 255))

            avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            avatar_img = avatar_img.resize((260, 260))

            mask = Image.new("L", avatar_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 260, 260), fill=255)
            base.paste(avatar_img, (80, 70), mask=mask)

            draw.text((380, 80), "TERVETULOA", font=font_iso, fill=(45, 85, 255, 255))
            
            name_text = member.name.upper()
            if len(name_text) > 12: name_text = name_text[:10] + ".."
            draw.text((380, 150), name_text, font=font_nimi, fill="white")
            
            draw.text((380, 280), "OSAKSI TERÄSTUPAA!", font=font_pieni, fill="gray")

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
            print(f"Virhe tervetuloviestissä: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))

