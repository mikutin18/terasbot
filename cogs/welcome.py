import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont
import io

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        
        if not config or "welcome_channel_id" not in config:
            return

        kanava = member.guild.get_channel(config["welcome_channel_id"])
        if not kanava:
            return

        try:
            # Luodaan moderni tumma tausta
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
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

            # Kirjoitetaan tekstit
            draw.text((360, 120), "TERVETULOA", fill=(45, 85, 255, 255))
            draw.text((360, 180), f"{member.name.upper()}", fill="white")
            draw.text((360, 250), "OSAKSI TERÄSTUPAA!", fill="gray")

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
            print(f"Virhe kuvassa: {e}")
            await kanava.send(f"👋 Tervetuloa {member.mention}!")

        if "member_role_id" in config:
            rooli = member.guild.get_role(config["member_role_id"])
            if rooli:
                await member.add_roles(rooli)

async def setup(bot):
    await bot.add_cog(Welcome(bot))import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont
import io

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        # Haetaan asetukset tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        
        if not config or "welcome_channel_id" not in config:
            return

        kanava = member.guild.get_channel(config["welcome_channel_id"])
        if not kanava:
            return

        try:
            # 1. Luodaan tyhjä tausta (1000x400) tummalla liukuvärillä
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (20, 20, 25, 255))
            draw = ImageDraw.Draw(base)
            
            # Piirretään yksinkertainen tyylikäs suorakulmio reunaan
            draw.rectangle([0, 0, 30, height], fill=(45, 85, 255, 255))

            # 2. Ladataan käyttäjän profiilikuva
            avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            avatar_img = avatar_img.resize((200, 200))

            # Tehdään profiilikuvasta pyöreä
            mask = Image.new("L", avatar_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 200, 200), fill=255)
            
            # Lätkäistään profiilikuva taustaan
            base.paste(avatar_img, (100, 100), mask=mask)

            # 3. Kirjoitetaan tekstit
            # Käytetään perusfonttia, jotta ei tule virheitä tiedostojen kanssa
            draw.text((350, 130), "TERVETULOA", fill=(45, 85, 255, 255))
            draw.text((350, 180), f"{member.name.upper()}", fill="white")
            draw.text((350, 240), "OSAKSI TERÄSTUPAA!", fill="gray")

            # 4. Tallennetaan ja lähetetään
            output = io.BytesIO()
            base.save(output, format="PNG")
            output.seek(0)
            
            tiedosto = discord.File(output, filename="tervetuloa.png")
            embed = discord.Embed(
                title=f"👋 Tervetuloa, {member.display_name}!",
                description=f"Hienoa saada sinut mukaan palvelimelle!",
                color=0x2d55ff
            )
            embed.set_image(url="attachment://tervetuloa.png")
            
            await kanava.send(file=tiedosto, embed=embed)

        except Exception as e:
            print(f"Virhe: {e}")
            await kanava.send(f"👋 Tervetuloa {member.mention}!")

        # Annetaan automaattinen rooli, jos se on asetettu
        if "member_role_id" in config:
            rooli = member.guild.get_role(config["member_role_id"])
            if rooli:
                await member.add_roles(rooli)

async def setup(bot):
    await bot.add_cog(Welcome(bot))

