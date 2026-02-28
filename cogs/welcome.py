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
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # Valitaan fontti (GitHubissasi ARIAL.TTF)
            f_file = "ARIAL.TTF" if os.path.exists("ARIAL.TTF") else "arial.ttf"
            
            try:
                f_iso = ImageFont.truetype(f_file, 40)
                f_nimi = ImageFont.truetype(f_file, 60)
                f_pieni = ImageFont.truetype(f_file, 26)
            except:
                f_iso = ImageFont.load_default(size=40)
                f_nimi = ImageFont.load_default(size=60)
                f_pieni = ImageFont.load_default(size=26)

            # Sivupalkki
            draw.rectangle([0, 0, 30, height], fill=(45, 85, 255, 255))

            # Profiilikuva
            av_bytes = await member.display_avatar.replace(size=256, format="png").read()
            av_img = Image.open(io.BytesIO(av_bytes)).convert("RGBA")
            av_img = av_img.resize((240, 240))

            mask = Image.new("L", av_img.size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 240, 240), fill=255)
            base.paste(av_img, (80, 80), mask=mask)

            # Varjostettu teksti -funktio
            def d_s(pos, text, font, color):
                draw.text((pos[0]+2, pos[1]+2), text, font=font, fill=(0,0,0,180))
                draw.text(pos, text, font=font, fill=color)

            d_s((380, 115), "TERVETULOA", f_iso, (45, 85, 255, 255))
            
            n_txt = member.name.upper()
            if len(n_txt) > 18: n_txt = n_txt[:15] + ".."
            d_s((380, 175), n_txt, f_nimi, "white")
            
            d_s((380, 265), "OSAKSI TERÄSTUPAA!", f_pieni, "gray")

            out = io.BytesIO()
            base.save(out, format="PNG")
            out.seek(0)
            
            await kanava.send(
                file=discord.File(out, filename="tervehdys.png"),
                embed=discord.Embed(
                    title=f"👋 Tervetuloa kotiin, {member.display_name}!",
                    color=0x2d55ff
                ).set_image(url="attachment://tervehdys.png")
            )
        except Exception as e:
            print(f"Error: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))
