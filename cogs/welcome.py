import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import os

# --- NAPPINÄKYMÄ (View) ---
class RooliValinta(discord.ui.View):
    def __init__(self, member_role_id=None, streamer_role_id=None):
        # Timeout=None tekee napeista pysyviä (jos ne rekisteröidään main.py:ssä)
        super().__init__(timeout=None)
        self.member_role_id = member_role_id
        self.streamer_role_id = streamer_role_id

    @discord.ui.button(label="Jäsen", style=discord.ButtonStyle.success, custom_id="nappi_jasen")
    async def jasen_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Jos rooli-id:tä ei ole luokassa (esim. uudelleenkäynnistyksen jälkeen), haetaan se configista
        if not self.member_role_id:
            conf = await interaction.client.config_col.find_one({"guild_id": interaction.guild.id})
            self.member_role_id = conf.get("member_role_id")
        await self.toggle_rooli(interaction, self.member_role_id)

    @discord.ui.button(label="Striimaaja", style=discord.ButtonStyle.primary, custom_id="nappi_striimaaja")
    async def striimaaja_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.streamer_role_id:
            conf = await interaction.client.config_col.find_one({"guild_id": interaction.guild.id})
            self.streamer_role_id = conf.get("streamer_role_id")
        await self.toggle_rooli(interaction, self.streamer_role_id)

    async def toggle_rooli(self, interaction, role_id):
        if not role_id:
            return await interaction.response.send_message("❌ Tätä roolia ei ole asetettu hallintapaneelista!", ephemeral=True)
        
        rooli = interaction.guild.get_role(int(role_id))
        if not rooli:
            return await interaction.response.send_message("❌ Roolia ei löytynyt palvelimelta. Ota yhteys ylläpitoon.", ephemeral=True)
        
        try:
            if rooli in interaction.user.roles:
                await interaction.user.remove_roles(rooli)
                await interaction.response.send_message(f"🗑️ Rooli **{rooli.name}** poistettu!", ephemeral=True)
            else:
                await interaction.user.add_roles(rooli)
                await interaction.response.send_message(f"✅ Rooli **{rooli.name}** lisätty!", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Minulla ei ole oikeuksia muokata rooleja. Tarkista roolihierarkia!", ephemeral=True)

# --- TERVETULOA-COG ---
class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        await self.send_welcome_message(member)

    async def send_welcome_message(self, member):
        # Haetaan asetukset tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if not config or "welcome_channel_id" not in config:
            return

        kanava = member.guild.get_channel(int(config["welcome_channel_id"]))
        if not kanava:
            return

        try:
            # --- Kuvankäsittely ---
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            # Fonttien haku
            f_file = "ARIAL.TTF" if os.path.exists("ARIAL.TTF") else "arial.ttf"
            try:
                f_iso = ImageFont.truetype(f_file, 45)
                f_nimi = ImageFont.truetype(f_file, 65)
                f_pieni = ImageFont.truetype(f_file, 28)
            except:
                f_iso = f_nimi = f_pieni = ImageFont.load_default()

            # Sivupalkki ja tekstit
            draw.rectangle([0, 0, 35, height], fill=(45, 85, 255, 255))
            
            # Avataren käsittely
            av_url = member.display_avatar.with_format("png").with_size(256)
            av_bytes = await av_url.read()
            av_img = Image.open(io.BytesIO(av_bytes)).convert("RGBA").resize((240, 240))
            
            # Pyöreä maski avattarelle
            mask = Image.new("L", av_img.size, 0)
            ImageDraw.Draw(mask).ellipse((0, 0, 240, 240), fill=255)
            base.paste(av_img, (100, 80), mask=mask)

            # Tekstin piirto varjostuksella
            def draw_text_with_shadow(pos, text, font, color):
                draw.text((pos[0]+3, pos[1]+3), text, font=font, fill=(0, 0, 0, 150))
                draw.text(pos, text, font=font, fill=color)

            draw_text_with_shadow((380, 110), "TERVETULOA", f_iso, (45, 85, 255, 255))
            
            user_name = member.name.upper()
            if len(user_name) > 15: user_name = user_name[:12] + "..."
            draw_text_with_shadow((380, 170), user_name, f_nimi, "white")
            
            draw_text_with_shadow((380, 260), f"OSAKSI {member.guild.name.upper()}A!", f_pieni, (200, 200, 200, 255))

            # Tallennus muistiin
            out = io.BytesIO()
            base.save(out, format="PNG")
            out.seek(0)

            # --- Viestin lähetys ---
            m_id = config.get("member_role_id")
            s_id = config.get("streamer_role_id")
            view = RooliValinta(m_id, s_id)

            embed = discord.Embed(
                title=f"👋 Tervetuloa kotiin, {member.display_name}!",
                description="Hienoa saada sinut mukaan! Valitse alta roolisi ilmoituksia varten.",
                color=0x2d55ff
            )
            embed.set_image(url="attachment://tervehdys.png")
            
            await kanava.send(
                file=discord.File(out, filename="tervehdys.png"),
                embed=embed,
                view=view
            )

        except Exception as e:
            print(f"Virhe tervetuloviestissä: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))
    # Rekisteröidään View, jotta napit toimivat uudelleenkäynnistyksen jälkeen
    bot.add_view(RooliValinta())
