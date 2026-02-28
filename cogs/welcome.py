import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import os

class RooliValinta(discord.ui.View):
    def __init__(self, member_role_id, streamer_role_id):
        super().__init__(timeout=None)
        self.member_role_id = member_role_id
        self.streamer_role_id = streamer_role_id

    @discord.ui.button(label="Jäsen", style=discord.ButtonStyle.success, custom_id="nappi_jasen")
    async def jasen_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_rooli(interaction, self.member_role_id)

    @discord.ui.button(label="Striimaaja", style=discord.ButtonStyle.primary, custom_id="nappi_striimaaja")
    async def striimaaja_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_rooli(interaction, self.streamer_role_id)

    async def toggle_rooli(self, interaction, role_id):
        if not role_id:
            return await interaction.response.send_message("❌ Tätä roolia ei ole asetettu!", ephemeral=True)
        rooli = interaction.guild.get_role(int(role_id))
        if not rooli:
            return await interaction.response.send_message("❌ Roolia ei löytynyt palvelimelta.", ephemeral=True)
        try:
            if rooli in interaction.user.roles:
                await interaction.user.remove_roles(rooli)
                await interaction.response.send_message(f"🗑️ Rooli **{rooli.name}** poistettu!", ephemeral=True)
            else:
                await interaction.user.add_roles(rooli)
                await interaction.response.send_message(f"✅ Rooli **{rooli.name}** lisätty!", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Oikeudet eivät riitä roolin muokkaamiseen!", ephemeral=True)

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        await self.send_welcome_message(member)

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
            f_file = "ARIAL.TTF" if os.path.exists("ARIAL.TTF") else "arial.ttf"
            try:
                f_iso, f_nimi, f_pieni = ImageFont.truetype(f_file, 40), ImageFont.truetype(f_file, 60), ImageFont.truetype(f_file, 26)
            except:
                f_iso, f_nimi, f_pieni = ImageFont.load_default(size=40), ImageFont.load_default(size=60), ImageFont.load_default(size=26)
            
            draw.rectangle([0, 0, 30, height], fill=(45, 85, 255, 255))
            av_bytes = await member.display_avatar.replace(size=256, format="png").read()
            av_img = Image.open(io.BytesIO(av_bytes)).convert("RGBA").resize((240, 240))
            mask = Image.new("L", av_img.size, 0)
            ImageDraw.Draw(mask).ellipse((0, 0, 240, 240), fill=255)
            base.paste(av_img, (80, 80), mask=mask)
            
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
            
            m_id = config.get("member_role_id")
            s_id = config.get("streamer_role_id")
            view = RooliValinta(m_id, s_id)
            
            await kanava.send(
                file=discord.File(out, filename="tervehdys.png"),
                embed=discord.Embed(
                    title=f"👋 Tervetuloa kotiin, {member.display_name}!",
                    description="Paina nappeja lisätäksesi tai poistaaksesi rooleja.",
                    color=0x2d55ff
                ).set_image(url="attachment://tervehdys.png"),
                view=view
            )
        except Exception as e:
            print(f"Error: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))
