import discord
from discord import app_commands
from discord.ext import commands
import io
import aiohttp
from PIL import Image, ImageDraw, ImageFont

# --- ROOLI-PAINIKKEET (Näkyvät viestin alla) ---
class RooliPainikkeet(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None) # Pitää napit toiminnassa aina

    async def hae_rooli_db(self, interaction, avain):
        config = await interaction.client.config_col.find_one({"guild_id": interaction.guild_id})
        if config and avain in config:
            return interaction.guild.get_role(config[avain])
        return None

    @discord.ui.button(label="Ota Jäsen-rooli ✨", style=discord.ButtonStyle.success, custom_id="role_jasen_pysyva")
    async def jasen_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        rooli = await self.hae_rooli_db(interaction, "jasen_rooli_id")
        if not rooli:
            return await interaction.response.send_message("❌ Jäsen-roolia ei ole vielä asetettu! `/aseta_jasen_rooli`", ephemeral=True)
        
        if rooli in interaction.user.roles:
            await interaction.user.remove_roles(rooli)
            await interaction.response.send_message(f"✅ Rooli poistettu: {rooli.name}", ephemeral=True)
        else:
            await interaction.user.add_roles(rooli)
            await interaction.response.send_message(f"✅ Rooli annettu: {rooli.name}", ephemeral=True)

    @discord.ui.button(label="Ota Striimaaja-rooli 🎥", style=discord.ButtonStyle.primary, custom_id="role_striimaaja_pysyva")
    async def striimaaja_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        rooli = await self.hae_rooli_db(interaction, "striimaaja_rooli_id")
        if not rooli:
            return await interaction.response.send_message("❌ Striimaaja-roolia ei ole vielä asetettu! `/aseta_striimaaja_rooli`", ephemeral=True)

        if rooli in interaction.user.roles:
            await interaction.user.remove_roles(rooli)
            await interaction.response.send_message(f"✅ Rooli poistettu: {rooli.name}", ephemeral=True)
        else:
            await interaction.user.add_roles(rooli)
            await interaction.response.send_message(f"✅ Rooli annettu: {rooli.name}", ephemeral=True)

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- KUVAN LUONTI ---
    async def luo_kuva(self, user):
        img = Image.new('RGBA', (600, 200), (43, 45, 49, 255))
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, 15, 200], fill=(45, 85, 255, 255)) # Sininen pystyviiva

        async with aiohttp.ClientSession() as session:
            async with session.get(user.display_avatar.with_size(128).url) as r:
                avatar_data = await r.read()
        
        avatar = Image.open(io.BytesIO(avatar_data)).convert("RGBA").resize((120, 120))
        mask = Image.new('L', (120, 120), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 120, 120), fill=255)
        img.paste(avatar, (40, 40), mask)

        try:
            f_pieni = ImageFont.truetype("cogs/font.ttf", 20)
            f_iso = ImageFont.truetype("cogs/font.ttf", 40)
        except:
            f_pieni = f_iso = ImageFont.load_default()

        draw.text((180, 50), "TERVETULOA", font=f_pieni, fill=(45, 85, 255, 255))
        draw.text((180, 80), user.display_name.upper(), font=f_iso, fill=(255, 255, 255, 255))
        draw.text((180, 130), f"Olet palvelimen {user.guild.member_count}. jäsen.", font=f_pieni, fill=(180, 180, 180, 255))

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return buf

    # --- VIESTIN LÄHETYS ---
    async def laheta_viesti(self, channel, user):
        kuva = await self.luo_kuva(user)
        tiedosto = discord.File(fp=kuva, filename="welcome.png")
        
        embed = discord.Embed(
            title=f"👋 Tervehdys, {user.display_name}!",
            description=f"Hienoa saada sinut mukaan **{user.guild.name}**-yhteisöön! ✨\n\nNappaa alta itsellesi sopivat roolit.",
            color=0x2d55ff
        )
        embed.set_image(url="attachment://welcome.png")

        # TÄSSÄ NE NAPIT TULEVAT MUKAAN: view=RooliPainikkeet()
        await channel.send(embed=embed, file=tiedosto, view=RooliPainikkeet())

    @commands.Cog.listener()
    async def on_member_join(self, member):
        conf = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if conf and "tervetuloa_kanava_id" in conf:
            kanava = member.guild.get_channel(conf["tervetuloa_kanava_id"])
            if kanava:
                await self.laheta_viesti(kanava, member)

    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa napit ja ulkoasu")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_cmd(self, interaction: discord.Interaction):
        await interaction.response.send_message("🛠️ Generoidaan...", ephemeral=True)
        await self.laheta_viesti(interaction.channel, interaction.user)

    # --- ASETUSKOMENNOT ---
    @app_commands.command(name="aseta_tervetuloa_kanava")
    async def set_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"tervetuloa_kanava_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_jasen_rooli")
    async def set_j(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"jasen_rooli_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: {rooli.name}", ephemeral=True)

    @app_commands.command(name="aseta_striimaaja_rooli")
    async def set_s(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"striimaaja_rooli_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: {rooli.name}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
    bot.add_view(RooliPainikkeet())
