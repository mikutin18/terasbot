import discord
from discord import app_commands
from discord.ext import commands
import io
import aiohttp
from PIL import Image, ImageDraw, ImageFont

# --- ROOLI-PAINIKKEIDEN LOGIIKKA (Tietokannasta hakeva) ---
class RooliPainikkeet(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    # Apufunktio roolin hakemiseen tietokannasta
    async def hae_rooli_db(self, interaction, rooli_avain):
        # interaction.client on itse botti, joten saamme tietokannan sitä kautta
        config = await interaction.client.config_col.find_one({"guild_id": interaction.guild_id})
        if config and rooli_avain in config:
            return interaction.guild.get_role(config[rooli_avain])
        return None

    @discord.ui.button(label="Ota Jäsen-rooli ✨", style=discord.ButtonStyle.success, custom_id="role_jasen")
    async def jasen_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        rooli = await self.hae_rooli_db(interaction, "jasen_rooli_id")
        
        if not rooli:
            return await interaction.response.send_message("❌ Ylläpito ei ole vielä määrittänyt Jäsen-roolia tälle palvelimelle! (`/aseta_jasen_rooli`)", ephemeral=True)

        if rooli in interaction.user.roles:
            await interaction.user.remove_roles(rooli)
            await interaction.response.send_message(f"❌ Poistettu rooli: {rooli.name}", ephemeral=True)
        else:
            await interaction.user.add_roles(rooli)
            await interaction.response.send_message(f"✅ Sinulle on annettu rooli: {rooli.name}", ephemeral=True)

    @discord.ui.button(label="Ota Striimaaja-rooli 🎥", style=discord.ButtonStyle.primary, custom_id="role_striimaaja")
    async def striimaaja_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        rooli = await self.hae_rooli_db(interaction, "striimaaja_rooli_id")
        
        if not rooli:
            return await interaction.response.send_message("❌ Ylläpito ei ole vielä määrittänyt Striimaaja-roolia tälle palvelimelle! (`/aseta_striimaaja_rooli`)", ephemeral=True)

        if rooli in interaction.user.roles:
            await interaction.user.remove_roles(rooli)
            await interaction.response.send_message(f"❌ Poistettu rooli: {rooli.name}", ephemeral=True)
        else:
            await interaction.user.add_roles(rooli)
            await interaction.response.send_message(f"✅ Sinulle on annettu rooli: {rooli.name}", ephemeral=True)

# --- PÄÄLUOKKA JA ASETUSKOMENNOT ---
class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # 1. ASETUSKOMENNOT (Vain ylläpitäjille)
    @app_commands.command(name="aseta_tervetuloa_kanava", description="📍 Aseta kanava, jonne tervetuloviestit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"tervetuloa_kanava_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetuloviestit lähetetään jatkossa kanavalle {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_jasen_rooli", description="🎭 Aseta rooli, jonka saa 'Ota Jäsen-rooli' -napista")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasen(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"jasen_rooli_id": rooli.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Jäsen-rooliksi asetettu: {rooli.name}", ephemeral=True)

    @app_commands.command(name="aseta_striimaaja_rooli", description="🎥 Aseta rooli, jonka saa 'Ota Striimaaja-rooli' -napista")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaaja(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"striimaaja_rooli_id": rooli.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimaaja-rooliksi asetettu: {rooli.name}", ephemeral=True)


    # 2. KUVAN PIIRTÄMINEN (Pysyy samana)
    async def luo_tervetulo_kuva(self, user):
        img = Image.new('RGBA', (600, 200), (43, 45, 49, 255))
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, 15, 200], fill=(45, 85, 255, 255))

        async with aiohttp.ClientSession() as session:
            async with session.get(user.display_avatar.with_size(128).url) as resp:
                avatar_bytes = await resp.read()
        
        avatar = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
        avatar = avatar.resize((120, 120))
        
        mask = Image.new('L', (120, 120), 0)
        draw_mask = ImageDraw.Draw(mask)
        draw_mask.ellipse((0, 0, 120, 120), fill=255)
        img.paste(avatar, (40, 40), mask)

        try:
            font_title = ImageFont.truetype("cogs/font.ttf", 20)
            font_name = ImageFont.truetype("cogs/font.ttf", 40)
            font_desc = ImageFont.truetype("cogs/font.ttf", 20)
        except IOError:
            font_title = font_name = font_desc = ImageFont.load_default()

        draw.text((180, 50), "TERVETULOA", font=font_title, fill=(45, 85, 255, 255))
        draw.text((180, 80), user.display_name.upper(), font=font_name, fill=(255, 255, 255, 255))
        draw.text((180, 130), f"Olet palvelimen {user.guild.member_count}. jäsen.", font=font_desc, fill=(180, 180, 180, 255))

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        buffer.seek(0)
        return buffer

    # 3. VIESTIN LÄHETYS
    async def laheta_tervetuloviesti(self, channel, user):
        kuva_puskuri = await self.luo_tervetulo_kuva(user)
        file = discord.File(fp=kuva_puskuri, filename="tervetuloa.png")

        embed = discord.Embed(
            title=f"👋 Tervehdys, {user.display_name}!",
            description=f"Hienoa saada sinut mukaan **{user.guild.name}**-yhteisöön! ✨\n\nNappaa alta itsellesi sopivat roolit.",
            color=0x2d55ff
        )
        embed.set_image(url="attachment://tervetuloa.png")

        await channel.send(embed=embed, file=file, view=RooliPainikkeet())

    # 4. AUTOMAATIO (Hakee kanavan tietokannasta)
    @commands.Cog.listener()
    async def on_member_join(self, member):
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        
        if config and "tervetuloa_kanava_id" in config:
            channel = member.guild.get_channel(config["tervetuloa_kanava_id"])
            if channel:
                await self.laheta_tervetuloviesti(channel, member)

    # 5. TESTIKOMENTO
    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa tervetuloilmoituksen ulkoasua")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, interaction: discord.Interaction):
        await interaction.response.send_message("🛠️ Luodaan testiviestiä...", ephemeral=True)
        await self.laheta_tervetuloviesti(interaction.channel, interaction.user)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
    bot.add_view(RooliPainikkeet())
