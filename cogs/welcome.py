import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont
import io

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        # Haetaan konfiguraatio tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        
        if not config or "welcome_channel_id" not in config:
            return

        # Varmistetaan että ID on int, muuten get_channel palauttaa None
        channel_id = int(config["welcome_channel_id"])
        kanava = member.guild.get_channel(channel_id)
        
        if not kanava:
            print(f"Virhe: Kanavaa ID:llä {channel_id} ei löytynyt.")
            return

        try:
            # Luodaan moderni tumma tausta
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # Ladataan fontit (Varmista että nämä löytyvät järjestelmästäsi tai käytä oletusta)
            try:
                # Windows: "arial.ttf", Linux: "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
                font_iso = ImageFont.truetype("arial.ttf", 60)
                font_nimi = ImageFont.truetype("arial.ttf", 80)
                font_pieni = ImageFont.truetype("arial.ttf", 40)
            except:
                font_iso = font_nimi = font_pieni = ImageFont.load_default()

            # Koristeellinen sininen palkki
            draw.rectangle([0, 0, 40, height], fill=(45, 85, 255, 255))

            # Haetaan ja pyöristetään profiilikuva
            avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            avatar_img = avatar_img.resize((220, 220))

            mask = Image.new("L", avatar_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 220, 220), fill=255)
            
            base.paste(avatar_img, (100, 90), mask=mask)

            # Kirjoitetaan tekstit oikeilla fonteilla
            draw.text((360, 80), "TERVETULOA", font=font_iso, fill=(45, 85, 255, 255))
            draw.text((360, 160), f"{member.name.upper()}", font=font_nimi, fill="white")
            draw.text((360, 260), "OSAKSI TERÄSTUPAA!", font=font_pieni, fill="gray")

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
            print(f"Virhe kuvan luonnissa: {e}")
            await kanava.send(f"👋 Tervetuloa {member.mention}! (Kuvan lataus epäonnistui)")

        # Automaattinen rooli
        if "member_role_id" in config:
            rooli_id = int(config["member_role_id"])
            rooli = member.guild.get_role(rooli_id)
            if rooli:
                try:
                    await member.add_roles(rooli)
                except discord.Forbidden:
                    print("Botilla ei ole oikeuksia antaa roolia.")

async def setup(bot):
    await bot.add_cog(Welcome(bot))
