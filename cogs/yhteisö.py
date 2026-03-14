import discord
from discord import app_commands
from discord.ext import commands
import io
import aiohttp
from PIL import Image, ImageDraw, ImageFont, ImageOps

# --- PYSYVÄT NAPIT ---
class RooliPainikkeet(discord.ui.View):
    def __init__(self, jasen_id, stream_id):
        super().__init__(timeout=None)
        self.jasen_id = jasen_id
        self.stream_id = stream_id

    @discord.ui.button(label="Jäsen ✨", style=discord.ButtonStyle.success, custom_id="role_jasen")
    async def jasen(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = interaction.guild.get_role(self.jasen_id)
        if role:
            if role in interaction.user.roles:
                await interaction.user.remove_roles(role)
                await interaction.response.send_message(f"Rooli **{role.name}** poistettu.", ephemeral=True)
            else:
                await interaction.user.add_roles(role)
                await interaction.response.send_message(f"Rooli **{role.name}** annettu! ✨", ephemeral=True)

    @discord.ui.button(label="Striimaaja 🎥", style=discord.ButtonStyle.primary, custom_id="role_streamer")
    async def stream(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = interaction.guild.get_role(self.stream_id)
        if role:
            if role in interaction.user.roles:
                await interaction.user.remove_roles(role)
                await interaction.response.send_message(f"Rooli **{role.name}** poistettu.", ephemeral=True)
            else:
                await interaction.user.add_roles(role)
                await interaction.response.send_message(f"Rooli **{role.name}** annettu! 🎥", ephemeral=True)

# --- TERVETULOA-MODUULI ---
class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        # Alustetaan napit tietokannasta restartin jälkeen
        cursor = self.bot.config_col.find({"welcome_config": {"$exists": True}})
        async for config in cursor:
            w = config["welcome_config"]
            self.bot.add_view(RooliPainikkeet(w["member_role"], w["streamer_role"]))

    async def luo_kuva(self, member):
        # Luodaan tumma tausta (Discord-tyylinen harmaa)
        width, height = 600, 250
        background = Image.new('RGBA', (width, height), (43, 45, 49, 255))
        draw = ImageDraw.Draw(background)

        # Haetaan avatar
        avatar_url = member.display_avatar.with_format("png").url
        async with aiohttp.ClientSession() as session:
            async with session.get(avatar_url) as response:
                if response.status == 200:
                    avatar_bytes = await response.read()
                else:
                    return None # Virhetilanne avatarin haussa

        avatar = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
        avatar = avatar.resize((150, 150))

        # Tehdään avatarista pyöreä
        mask = Image.new('L', (150, 150), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.ellipse((0, 0, 150, 150), fill=255)
        
        output_avatar = ImageOps.fit(avatar, (150, 150))
        output_avatar.putalpha(mask)

        # Liitetään avatar taustaan
        background.paste(output_avatar, (30, 50), output_avatar)

        # Tekstien piirto
        # Huom: Jos käytät Linux-palvelinta (esim. VPS), varmista fontin polku. 
        # Windowsilla "arial.ttf" toimii usein suoraan.
        try:
            font_title = ImageFont.truetype("arial.ttf", 45)
            font_name = ImageFont.truetype("arial.ttf", 35)
            font_stats = ImageFont.truetype("arial.ttf", 20)
        except:
            font_title = font_name = font_stats = ImageFont.load_default()

        draw.text((210, 60), "TERVETULOA!", fill=(255, 255, 255), font=font_title)
        draw.text((210, 115), f"{member.name}", fill=(46, 204, 113), font=font_name)
        draw.text((210, 170), f"Olet palvelimen {member.guild.member_count}. jäsen", fill=(200, 200, 200), font=font_stats)

        # Tallennetaan puskuriin
        buf = io.BytesIO()
        background.save(buf, format="PNG")
        buf.seek(0)
        return buf

    @commands.Cog.listener()
    async def on_member_join(self, member):
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if config and "welcome_config" in config:
            w = config["welcome_config"]
            channel = member.guild.get_channel(w["channel_id"])
            
            if channel:
                kuva_buf = await self.luo_kuva(member)
                if kuva_buf:
                    file = discord.File(kuva_buf, filename="welcome.png")
                    view = RooliPainikkeet(w["member_role"], w["streamer_role"])
                    
                    await channel.send(
                        content=f"👋 Tervetuloa palvelimelle, {member.mention}!",
                        file=file,
                        view=view
                    )

    # --- KOMENNOT ---

    @app_commands.command(name="aseta_tervetuloa", description="📍 Aseta kanava, jäsen- ja striimaajaroolit")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, it: discord.Interaction, kanava: discord.TextChannel, jasen: discord.Role, striimaaja: discord.Role):
        data = {
            "channel_id": kanava.id,
            "member_role": jasen.id,
            "streamer_role": striimaaja.id
        }
        await self.bot.config_col.update_one(
            {"guild_id": it.guild.id},
            {"$set": {"welcome_config": data}},
            upsert=True
        )
        self.bot.add_view(RooliPainikkeet(jasen.id, striimaaja.id))
        await it.response.send_message(f"✅ Tervetulojärjestelmä asetettu kanavalle {kanava.mention}!", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa tervetulokuvaa ja nappeja")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, it: discord.Interaction):
        await it.response.defer(ephemeral=True)
        
        config = await self.bot.config_col.find_one({"guild_id": it.guild.id})
        if not config or "welcome_config" not in config:
            return await it.followup.send("❌ Aja ensin `/aseta_tervetuloa`!")

        w = config["welcome_config"]
        kuva_buf = await self.luo_kuva(it.user)
        
        if kuva_buf:
            file = discord.File(kuva_buf, filename="welcome_test.png")
            view = RooliPainikkeet(w["member_role"], w["streamer_role"])
            await it.followup.send("Laukaistaan testi...", ephemeral=True)
            await it.channel.send(content=f"**TESTI:** {it.user.mention}", file=file, view=view)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
