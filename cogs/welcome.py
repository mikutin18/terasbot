import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import os

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testaa_tervetuloa", description="🧪 Simuloi tervetuloviestin lähetystä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        """Tämä komento pakottaa tervetuloviestin näkyviin heti."""
        await interaction.response.defer(ephemeral=True)
        # Kutsutaan suoraan logiikkaa
        await self.send_welcome_message(interaction.user)
        await interaction.followup.send("✅ Tervetulotesti suoritettu!")

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Automaattinen viesti kun joku oikeasti liittyy."""
        await self.send_welcome_message(member)

    async def send_welcome_message(self, member):
        # HUOM: Käytetään samoja avaimia kuin Admin-moduulissa!
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if not config or "welcome_channel_id" not in config:
            return

        kanava = member.guild.get_channel(int(config["welcome_channel_id"]))
        if not kanava: 
            return

        try:
            # --- Kuvankäsittely (Kuten aiemmassa toimivassa koodissasi) ---
            width, height = 1000, 400
            base = Image.new('RGBA', (width, height), (25, 25, 30, 255))
            draw = ImageDraw.Draw(base)
            
            font_paths = ["ARIAL.TTF", "arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
            f_path = next((p for p in font_paths if os.path.exists(p)), None)
            f_iso = ImageFont.truetype(f_path, 45) if f_path else ImageFont.load_default()
            f_nimi = ImageFont.truetype(f_path, 65) if f_path else ImageFont.load_default()

            # Piirretään grafiikka (Sivupalkki ja tekstit)
            draw.rectangle([0, 0, 35, height], fill=(45, 85, 255, 255))
            
            # Avatar
            av_bytes = await member.display_avatar.with_format("png").read()
            av_img = Image.open(io.BytesIO(av_bytes)).convert("RGBA").resize((240, 240))
            base.paste(av_img, (100, 80)) # Yksinkertaistettu testiä varten

            draw.text((380, 110), "TERVETULOA", font=f_iso, fill=(45, 85, 255))
            draw.text((380, 170), member.name.upper(), font=f_nimi, fill="white")

            out = io.BytesIO()
            base.save(out, format="PNG")
            out.seek(0)

            # --- Nappien haku tietokannasta ---
            # Käytetään RooliValinta-näkymää (varmista että se on määritelty)
            from cogs.welcome_views import RooliValinta 
            view = RooliValinta(
                member_role_id=config.get("member_role_id"), 
                streamer_role_id=config.get("streamer_role_id")
            )

            embed = discord.Embed(
                title=f"👋 Tervetuloa kotiin, {member.display_name}!",
                description=f"Kiva saada sinut mukaan **{member.guild.name}** -palvelimelle! ✨\n\nOlet palvelimen **{member.guild.member_count}**. jäsen.",
                color=0x2d55ff
            )
            embed.set_image(url="attachment://welcome.png")

            await kanava.send(
                file=discord.File(out, filename="welcome.png"),
                embed=embed,
                view=view
            )

        except Exception as e:
            print(f"Virhe tervetuloviestissä: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io

# --- ROOLINAPPI (JÄSEN-NAPPI) ---
class RooliNappi(discord.ui.View):
    def __init__(self, rooli_id: int):
        super().__init__(timeout=None) # Pysyvä näkymä
        self.rooli_id = rooli_id

    @discord.ui.button(label="Ryhdy Jäseneksi", style=discord.ButtonStyle.success, custom_id="jasen_nappi_pysyva", emoji="✅")
    async def ota_rooli(self, interaction: discord.Interaction, button: discord.ui.Button):
        rooli = interaction.guild.get_role(self.rooli_id)
        
        if not rooli:
            return await interaction.response.send_message("❌ Roolia ei löydy. Ota yhteys ylläpitoon.", ephemeral=True)

        if rooli in interaction.user.roles:
            await interaction.user.remove_roles(rooli)
            await interaction.response.send_message(f"👋 Rooli **{rooli.name}** poistettu.", ephemeral=True)
        else:
            await interaction.user.add_roles(rooli)
            await interaction.response.send_message(f"🎉 Tervetuloa! Sinulle on annettu rooli: **{rooli.name}**", ephemeral=True)

# --- TERVETULOA-MODUULI ---
class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="aseta_tervetuloa", description="🖼️ Aseta kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.db.config.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"welcome_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetuloviestit ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="🎭 Aseta rooli jonka Jäsen-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.db.config.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"member_role_id": rooli.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Jäsen-rooliksi asetettu: **{rooli.name}**. Voit nyt luoda napin komennolla `/luo_jasennappi`.")

    @app_commands.command(name="luo_jasennappi", description="🔘 Luo viesti jossa on Jäsen-roolinappi")
    @app_commands.checks.has_permissions(administrator=True)
    async def create_button(self, interaction: discord.Interaction):
        data = await self.bot.db.config.find_one({"guild_id": interaction.guild.id})
        if not data or "member_role_id" not in data:
            return await interaction.response.send_message("❌ Aseta ensin rooli komennolla `/aseta_jasenrooli`.", ephemeral=True)

        rooli_id = data["member_role_id"]
        embed = discord.Embed(
            title="Tervetuloa yhteisöön!",
            description="Paina alla olevaa nappia saadaksesi jäsenroolin ja päästäksesi palvelimelle.",
            color=discord.Color.green()
        )
        await interaction.channel.send(embed=embed, view=RooliNappi(rooli_id))
        await interaction.response.send_message("✅ Jäsen-nappi luotu!", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="📸 Testaa miltä tervetulokuva näyttää")
    async def test_welcome(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Luodaan testikuvaa...", ephemeral=True)
        self.bot.dispatch("member_join", interaction.user)

    @commands.Cog.listener()
    async def on_member_join(self, member):
        data = await self.bot.db.config.find_one({"guild_id": member.guild.id})
        if not data or "welcome_channel" not in data: return
        
        channel = member.guild.get_channel(data["welcome_channel"])
        if not channel: return

        # Kuvankäsittely
        try:
            # Luodaan tausta (tumma teema)
            background = Image.new('RGB', (1000, 400), color=(44, 47, 51))
            draw = ImageDraw.Draw(background)
            
            # Yritetään ladata fontti, käytetään oletusta jos ei löydy
            try:
                font_iso = ImageFont.truetype("ARIAL.TTF", 80)
                font_pieni = ImageFont.truetype("ARIAL.TTF", 50)
            except:
                font_iso = ImageFont.load_default()
                font_pieni = ImageFont.load_default()
            
            draw.text((300, 130), "TERVETULOA!", fill=(255, 255, 255), font=font_iso)
            draw.text((300, 220), f"{member.name}", fill=(255, 204, 0), font=font_pieni)

            with io.BytesIO() as image_binary:
                background.save(image_binary, 'PNG')
                image_binary.seek(0)
                await channel.send(
                    content=f"👋 Tervetuloa palvelimelle {member.mention}!",
                    file=discord.File(fp=image_binary, filename='welcome.png')
                )
        except Exception as e:
            print(f"Virhe tervetulokuvan luonnissa: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))import discord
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


