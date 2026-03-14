import discord
from discord import app_commands
from discord.ext import commands
import io
import aiohttp
import datetime
from PIL import Image, ImageDraw, ImageFont, ImageOps

# --- PYSYVÄT NAPIT ---
class RooliPainikkeet(discord.ui.View):
    def __init__(self, jasen_id, stream_id):
        super().__init__(timeout=None)
        self.jasen_id = jasen_id
        self.stream_id = stream_id

    @discord.ui.button(label="Jäsen ✨", style=discord.ButtonStyle.success, custom_id="role_jasen_main")
    async def jasen(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = interaction.guild.get_role(self.jasen_id)
        if role:
            if role in interaction.user.roles:
                await interaction.user.remove_roles(role)
                await interaction.response.send_message(f"Rooli **{role.name}** poistettu.", ephemeral=True)
            else:
                await interaction.user.add_roles(role)
                await interaction.response.send_message(f"Rooli **{role.name}** annettu! ✨", ephemeral=True)

    @discord.ui.button(label="Striimaaja 🎥", style=discord.ButtonStyle.primary, custom_id="role_stream_main")
    async def stream(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = interaction.guild.get_role(self.stream_id)
        if role:
            if role in interaction.user.roles:
                await interaction.user.remove_roles(role)
                await interaction.response.send_message(f"Rooli **{role.name}** poistettu.", ephemeral=True)
            else:
                await interaction.user.add_roles(role)
                await interaction.response.send_message(f"Rooli **{role.name}** annettu! 🎥", ephemeral=True)

# --- PÄÄ-COG ---
class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        # Alustetaan napit tietokannasta uudelleenkäynnistyksen jälkeen
        if self.bot.config_col:
            cursor = self.bot.config_col.find({"welcome_config": {"$exists": True}})
            async for config in cursor:
                w = config["welcome_config"]
                self.bot.add_view(RooliPainikkeet(w["member_role"], w["streamer_role"]))

    async def luo_kuva(self, member):
        # Taustan luonti (600x300, jotta mahtuu enemmän infoa)
        width, height = 700, 300
        background = Image.new('RGBA', (width, height), (35, 36, 40, 255))
        draw = ImageDraw.Draw(background)

        # Haetaan avatar
        avatar_url = member.display_avatar.with_format("png").url
        async with aiohttp.ClientSession() as session:
            async with session.get(avatar_url) as response:
                avatar_bytes = await response.read()

        avatar = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA").resize((180, 180))
        
        # Pyöreä avatar reunuksella
        mask = Image.new('L', (180, 180), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 180, 180), fill=255)
        avatar.putalpha(mask)
        
        # Piirretään valkoinen rengas avatarin ympärille
        draw.ellipse((35, 55, 225, 245), outline=(255, 255, 255), width=5)
        background.paste(avatar, (40, 60), avatar)

        # Tekstien asettelu
        tanaan = datetime.datetime.now().strftime("%d.%m.%Y")
        try:
            f_title = ImageFont.truetype("arial.ttf", 45)
            f_name = ImageFont.truetype("arial.ttf", 35)
            f_info = ImageFont.truetype("arial.ttf", 22)
        except:
            f_title = f_name = f_info = ImageFont.load_default()

        draw.text((260, 50), f"TERVETULOA!", fill=(255, 255, 255), font=f_title)
        draw.text((260, 105), f"{member.name}", fill=(46, 204, 113), font=f_name)
        
        draw.rectangle([260, 155, 650, 157], fill=(255, 255, 255)) # Jakoviiva
        
        draw.text((260, 175), f"📍 Palvelin: {member.guild.name}", fill=(200, 200, 200), font=f_info)
        draw.text((260, 205), f"📅 Liittyi: {tanaan}", fill=(200, 200, 200), font=f_info)
        draw.text((260, 235), f"👥 Jäsen nro: #{member.guild.member_count}", fill=(200, 200, 200), font=f_info)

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
                file = discord.File(kuva_buf, filename="welcome.png")
                view = RooliPainikkeet(w["member_role"], w["streamer_role"])
                await channel.send(content=f"👋 Tervetuloa, {member.mention}!", file=file, view=view)

    @app_commands.command(name="aseta_tervetuloa", description="📍 Määritä kanava ja napilla annettavat roolit")
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_welcome(self, it: discord.Interaction, kanava: discord.TextChannel, jasen: discord.Role, striimaaja: discord.Role):
        data = {"channel_id": kanava.id, "member_role": jasen.id, "streamer_role": striimaaja.id}
        await self.bot.config_col.update_one({"guild_id": it.guild.id}, {"$set": {"welcome_config": data}}, upsert=True)
        self.bot.add_view(RooliPainikkeet(jasen.id, striimaaja.id))
        await it.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa uutta tervetulokuvaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, it: discord.Interaction):
        await it.response.defer(ephemeral=True)
        config = await self.bot.config_col.find_one({"guild_id": it.guild.id})
        if not config: return await it.followup.send("❌ Aja ensin `/aseta_tervetuloa`!")
        
        kuva_buf = await self.luo_kuva(it.user)
        file = discord.File(kuva_buf, filename="welcome_test.png")
        view = RooliPainikkeet(config["welcome_config"]["member_role"], config["welcome_config"]["streamer_role"])
        await it.followup.send("Laukaistaan testi...", ephemeral=True)
        await it.channel.send(content=f"**TESTI:** {it.user.mention}", file=file, view=view)

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
