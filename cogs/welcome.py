import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import os

# --- 1. ROOLINAPIT (Näkymä) ---
class RooliValinta(discord.ui.View):
    def __init__(self, member_role_id=None, streamer_role_id=None):
        super().__init__(timeout=None) # Pysyvä näkymä
        self.member_role_id = member_role_id
        self.streamer_role_id = streamer_role_id

    @discord.ui.button(label="Ota Jäsen-rooli ✨", style=discord.ButtonStyle.success, custom_id="nappi_jasen")
    async def jasen_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_rooli(interaction, self.member_role_id, "jäsen")

    @discord.ui.button(label="Ota Striimaaja-rooli 🎥", style=discord.ButtonStyle.primary, custom_id="nappi_striimaaja")
    async def striimaaja_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_rooli(interaction, self.streamer_role_id, "striimaaja")

    async def toggle_rooli(self, interaction, role_id, nimi):
        if not role_id:
            return await interaction.response.send_message(f"❌ {nimi.capitalize()}-roolia ei ole määritetty (/aseta_jasenrooli).", ephemeral=True)
        
        rooli = interaction.guild.get_role(int(role_id))
        if not rooli:
            return await interaction.response.send_message("❌ Roolia ei löytynyt palvelimelta.", ephemeral=True)
        
        if rooli in interaction.user.roles:
            await interaction.user.remove_roles(rooli)
            await interaction.response.send_message(f"🗑️ Rooli **{rooli.name}** poistettu!", ephemeral=True)
        else:
            await interaction.user.add_roles(rooli)
            await interaction.response.send_message(f"✅ Sinulle on annettu rooli: **{rooli.name}**!", ephemeral=True)

# --- 2. TERVETULOA-MODUULI ---
class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testaa_tervetuloa", description="🧪 Simuloi tervetuloviestin lähetystä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        """Käynnistää testiviestin välittömästi."""
        await interaction.response.send_message("🔄 Generoidaan testiä...", ephemeral=True)
        await self.send_welcome_message(interaction.user)

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Automaattinen lähetys kun uusi jäsen liittyy."""
        await self.send_welcome_message(member)

    async def send_welcome_message(self, member):
        # Haetaan asetukset - Varmistettu että avaimet täsmäävät Admin-moduuliin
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
            
            # Fonttien lataus
            f_path = next((p for p in ["ARIAL.TTF", "arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if os.path.exists(p)), None)
            f_iso = ImageFont.truetype(f_path, 45) if f_path else ImageFont.load_default()
            f_nimi = ImageFont.truetype(f_path, 65) if f_path else ImageFont.load_default()

            # Sininen sivupalkki
            draw.rectangle([0, 0, 35, height], fill=(45, 85, 255, 255))
            
            # Avatarin haku ja pyöristys (yksinkertaistettu versio)
            av_bytes = await member.display_avatar.with_format("png").read()
            av_img = Image.open(io.BytesIO(av_bytes)).convert("RGBA").resize((240, 240))
            base.paste(av_img, (100, 80)) 

            # Tekstit
            draw.text((380, 110), "TERVETULOA", font=f_iso, fill=(45, 85, 255))
            u_name = member.name.upper()
            draw.text((380, 170), u_name[:15], font=f_nimi, fill="white")
            draw.text((380, 260), f"Olet palvelimen {member.guild.member_count}. jäsen.", font=f_iso, fill=(200, 200, 200))

            out = io.BytesIO()
            base.save(out, format="PNG")
            out.seek(0)

            # --- Viestin lähetys nappeineen ---
            # Luodaan näkymä tietokannasta löytyvillä rooleilla
            view = RooliValinta(
                member_role_id=config.get("member_role_id"), 
                streamer_role_id=config.get("streamer_role_id")
            )

            embed = discord.Embed(
                title=f"👋 Tervetuloa, {member.display_name}!",
                description=f"Kiva saada sinut mukaan **{member.guild.name}**-palvelimelle! ✨",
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
    await bot.add_cog(Welcome(bot))
    # Rekisteröidään napit, jotta ne toimivat botin uudelleenkäynnistyksen jälkeen
    bot.add_view(RooliValinta())
