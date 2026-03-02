import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import io
import os

# --- 1. ROOLINAPIT (Näkymä) ---
class RooliValinta(discord.ui.View):
    def __init__(self, bot):
        # Asetetaan timeout=None, jotta napit ovat pysyviä (Persistent)
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="Ota Jäsen-rooli ✨", style=discord.ButtonStyle.success, custom_id="nappi_jasen")
    async def jasen_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_rooli(interaction, "member_role_id")

    @discord.ui.button(label="Ota Striimaaja-rooli 🎥", style=discord.ButtonStyle.primary, custom_id="nappi_striimaaja")
    async def striimaaja_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_rooli(interaction, "streamer_role_id")

    async def toggle_rooli(self, interaction, config_key):
        """Hakee roolin dynaamisesti tietokannasta ja antaa/poistaa sen."""
        # Haetaan konfiguraatio klikkaushetkellä dynaamisuuden varmistamiseksi
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        
        if not config or config_key not in config:
            return await interaction.response.send_message(
                "❌ Tätä roolia ei ole vielä määritetty hallintapaneelista.", ephemeral=True
            )
        
        role_id = config[config_key]
        rooli = interaction.guild.get_role(int(role_id))
        
        if not rooli:
            return await interaction.response.send_message(
                "❌ Määritettyä roolia ei löytynyt palvelimelta. Tarkista asetukset.", ephemeral=True
            )
        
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

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Automaattinen lähetys kun uusi jäsen liittyy."""
        await self.send_welcome_message(member)

    @app_commands.command(name="testaa_tervetuloa", description="🧪 Testaa tervetuloviestin ulkoasua")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        """Manuaalinen testi ylläpidolle."""
        await interaction.response.defer(ephemeral=True)
        # Käytetään komennon suorittajaa "testijäsenenä"
        await self.send_welcome_message(interaction.user)
        await interaction.followup.send("✅ Testiviesti lähetetty määritetylle kanavalle!", ephemeral=True)

    async def send_welcome_message(self, member):
        """Generoi tervetulokuvan ja lähettää viestin nappeineen."""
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
            # Käytetään 'with'-lausetta resurssien hallintaan (RAM-säästö)
            with Image.new('RGBA', (width, height), (25, 25, 30, 255)) as base:
                draw = ImageDraw.Draw(base)
                
                # Fonttien haku järjestelmästä tai oletusfontti
                f_path = next((p for p in ["ARIAL.TTF", "arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if os.path.exists(p)), None)
                f_iso = ImageFont.truetype(f_path, 45) if f_path else ImageFont.load_default()
                f_nimi = ImageFont.truetype(f_path, 65) if f_path else ImageFont.load_default()

                # Sininen korostuspalkki vasemmalla
                draw.rectangle([0, 0, 35, height], fill=(45, 85, 255, 255))
                
                # Käyttäjän avatarin haku
                av_bytes = await member.display_avatar.with_format("png").read()
                with Image.open(io.BytesIO(av_bytes)).convert("RGBA").resize((240, 240)) as av_img:
                    # Liitetään avatar pohjaan
                    base.paste(av_img, (100, 80), av_img) 

                # Tekstien piirtäminen kuvituksen mukaisesti
                draw.text((380, 110), "TERVETULOA", font=f_iso, fill=(45, 85, 255))
                u_name = member.name.upper()
                draw.text((380, 170), u_name[:15], font=f_nimi, fill="white")
                draw.text((380, 260), f"Olet palvelimen {member.guild.member_count}. jäsen.", font=f_iso, fill=(200, 200, 200))

                # Tallennus tavuiksi
                out = io.BytesIO()
                base.save(out, format="PNG")
                out.seek(0)

                # --- Viestin lähetys ---
                # Luodaan näkymä ja välitetään bot-olio ID-hakuja varten
                view = RooliValinta(self.bot)

                embed = discord.Embed(
                    title=f"👋 Tervetuloa, {member.display_name}!",
                    description=f"Kiva saada sinut mukaan **{member.guild.name}**-palvelimelle! ✨\n\nVoit ottaa rooleja alla olevista napeista.",
                    color=0x2d55ff
                )
                embed.set_image(url="attachment://welcome.png")

                await kanava.send(
                    file=discord.File(out, filename="welcome.png"),
                    embed=embed,
                    view=view
                )
                out.close()

        except Exception as e:
            print(f"⚠️ Virhe tervetuloviestin generoinnissa: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))
    # Rekisteröidään napit pysyviksi botin globaaliin tilaan
    bot.add_view(RooliValinta(bot))
