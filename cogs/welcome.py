import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import os

# --- NAPPINÄKYMÄ (View) ---
class RooliValinta(discord.ui.View):
    def __init__(self, member_role_id=None, streamer_role_id=None):
        super().__init__(timeout=None)
        self.member_role_id = member_role_id
        self.streamer_role_id = streamer_role_id

    @discord.ui.button(label="Jäsen", style=discord.ButtonStyle.success, custom_id="nappi_jasen", emoji="🤝")
    async def jasen_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.member_role_id:
            conf = await interaction.client.config_col.find_one({"guild_id": interaction.guild.id})
            self.member_role_id = conf.get("member_role_id") if conf else None
        await self.toggle_rooli(interaction, self.member_role_id)

    @discord.ui.button(label="Striimaaja", style=discord.ButtonStyle.primary, custom_id="nappi_striimaaja", emoji="🎥")
    async def striimaaja_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.streamer_role_id:
            conf = await interaction.client.config_col.find_one({"guild_id": interaction.guild.id})
            self.streamer_role_id = conf.get("streamer_role_id") if conf else None
        await self.toggle_rooli(interaction, self.streamer_role_id)

    async def toggle_rooli(self, interaction, role_id):
        if not role_id:
            return await interaction.response.send_message("❌ Tätä roolia ei ole asetettu hallintapaneelista!", ephemeral=True)
        
        rooli = interaction.guild.get_role(int(role_id))
        if not rooli:
            return await interaction.response.send_message("❌ Roolia ei löytynyt. Ota yhteys ylläpitoon.", ephemeral=True)
        
        try:
            if rooli in interaction.user.roles:
                await interaction.user.remove_roles(rooli)
                await interaction.response.send_message(f"🗑️ Rooli **{rooli.name}** poistettu!", ephemeral=True)
            else:
                await interaction.user.add_roles(rooli)
                await interaction.response.send_message(f"✅ Rooli **{rooli.name}** lisätty!", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Oikeudet eivät riitä. Tarkista botin roolin sijoitus hierarkiassa!", ephemeral=True)

# --- TERVETULOA-COG ---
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
        if not kanava: return

        try:
            # --- Kuvankäsittely ---
            width, height = 1000, 400
            # Taustaväri tai voit ladata kuvan: Image.open("tausta.png")
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # Fonttien haku (etsitään useasta paikasta)
            font_paths = ["ARIAL.TTF", "arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
            f_path = next((p for p in font_paths if os.path.exists(p)), None)
            
            if f_path:
                f_iso = ImageFont.truetype(f_path, 45)
                f_nimi = ImageFont.truetype(f_path, 65)
                f_pieni = ImageFont.truetype(f_path, 28)
            else:
                f_iso = f_nimi = f_pieni = ImageFont.load_default()

            # Sivupalkki korostusvärillä
            draw.rectangle([0, 0, 35, height], fill=(45, 85, 255, 255))
            
            # Avataren käsittely
            av_url = member.display_avatar.with_format("png").with_size(256)
            av_bytes = await av_url.read()
            av_img = Image.open(io.BytesIO(av_bytes)).convert("RGBA").resize((240, 240))
            
            # Pyöreä maski (anti-alias-kikka: piirretään 4x isompana ja pienennetään)
            mask_size = (240 * 4, 240 * 4)
            mask = Image.new("L", mask_size, 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0) + mask_size, fill=255)
            mask = mask.resize((240, 240), Image.LANCZOS)
            
            base.paste(av_img, (100, 80), mask=mask)

            # Varjostettu tekstifunktio
            def draw_text_shadow(pos, text, font, color):
                draw.text((pos[0]+3, pos[1]+3), text, font=font, fill=(0, 0, 0, 180))
                draw.text(pos, text, font=font, fill=color)

            draw_text_shadow((380, 110), "TERVETULOA", f_iso, (45, 85, 255, 255))
            
            u_name = member.name.upper()
            if len(u_name) > 15: u_name = u_name[:12] + "..."
            draw_text_shadow((380, 170), u_name, f_nimi, "white")
            
            draw_text_shadow((380, 260), f"OSAKSI {member.guild.name.upper()}A!", f_pieni, (200, 200, 200, 255))

            out = io.BytesIO()
            base.save(out, format="PNG")
            out.seek(0)

            # --- Viestin lähetys ---
            view = RooliValinta(config.get("member_role_id"), config.get("streamer_role_id"))
            
            embed = discord.Embed(
                title=f"👋 Tervetuloa kotiin, {member.display_name}!",
                description=f"Hienoa saada sinut mukaan **{member.guild.name}**-palvelimelle!\n\nValitse alta roolisi, niin saat oikeat kanavat näkyviin.",
                color=0x2d55ff
            )
            embed.set_image(url="attachment://welcome.png")
            
            await kanava.send(
                file=discord.File(out, filename="welcome.png"),
                embed=embed,
                view=view
            )

        except Exception as e:
            print(f"Error in welcome message: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))
    bot.add_view(RooliValinta())
