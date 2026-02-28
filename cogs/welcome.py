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
        await self.send_welcome_message(member)

    @app_commands.command(name="testaa_tervetuloa", description="Testaa tervetuloilmoitusta")
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        await interaction.response.send_message("Testataan tervetuloilmoitusta...", ephemeral=True)
        await self.send_welcome_message(interaction.user)

    async def send_welcome_message(self, member):
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if not config or "welcome_channel_id" not in config:
            return

        kanava = member.guild.get_channel(int(config["welcome_channel_id"]))
        if not kanava:
            return

        try:
            # Luodaan tausta
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # FONTTIEN LATAUS (Huomioitu isoin kirjaimin nimetyt tiedostot)
            font_path = "ARIAL.TTF" if os.path.exists("ARIAL.TTF") else "arial.ttf"
            
            try:
                font_iso = ImageFont.truetype(font_path, 60)
                font_nimi = ImageFont.truetype(font_path, 100) # Tehty vielä isommaksi!
                font_pieni = ImageFont.truetype(font_path, 40)
            except:
                font_iso = ImageFont.load_default(size=60)
                font_nimi = ImageFont.load_default(size=100)
                font_pieni = ImageFont.load_default(size=40)

            # Tyylikäs sininen palkki vasemmassa reunassa
            draw.rectangle([0, 0, 40, height], fill=(45, 85, 255, 255))

            # Profiilikuvan haku ja pyöristys
            avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            avatar_img = avatar_img.resize((260, 260))

            mask = Image.new("L", avatar_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 260, 260), fill=255)
            base.paste(avatar_img, (80, 70), mask=mask)

            # TEKSTIT (Säädetty koordinaatit kohdalleen)
            draw.text((380, 80), "TERVETULOA", font=font_iso, fill=(45, 85, 255, 255))
            
            # Käyttäjänimi (Valkoinen ja erittäin iso)
            name_text = member.name.upper()
            if len(name_text) > 12: name_text = name_text[:10] + ".."
            draw.text((380, 150), name_text, font=font_nimi, fill="white")
            
            # Alaotsikko
            draw.text((380, 280), "OSAKSI TERÄSTUPAA!", font=font_pieni, fill="gray")

            # Kuvan valmistelu lähetykseen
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
            print(f"Virhe: {e}")
            await kanava.send(f"👋 Tervetuloa {member.mention}!")

async def setup(bot):
    await bot.add_cog(Welcome(bot))
