import discord
from discord import app_commands
from discord.ext import commands
import io
import aiohttp
import os
from PIL import Image, ImageDraw, ImageFont

class RooliPainikkeet(discord.ui.View):
    """Näkymä, joka sisältää itsestään otettavat roolit."""
    def __init__(self):
        super().__init__(timeout=None)

    async def hae_rooli_db(self, interaction, avain):
        # Haetaan botin config-kokoelmasta rooli-id
        config = await interaction.client.config_col.find_one({"guild_id": interaction.guild_id})
        if config and avain in config:
            return interaction.guild.get_role(int(config[avain]))
        return None

    async def muokkaa_roolia(self, interaction: discord.Interaction, avain: str):
        rooli = await self.hae_rooli_db(interaction, avain)
        if not rooli:
            return await interaction.response.send_message("❌ Tätä roolia ei ole määritetty botin asetuksiin!", ephemeral=True)
        
        try:
            if rooli in interaction.user.roles:
                await interaction.user.remove_roles(rooli)
                await interaction.response.send_message(f"✅ Rooli poistettu: **{rooli.name}**", ephemeral=True)
            else:
                await interaction.user.add_roles(rooli)
                await interaction.response.send_message(f"✅ Rooli annettu: **{rooli.name}**", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Minulla ei ole oikeuksia hallita tätä roolia. Tarkista roolijärjestys!", ephemeral=True)

    @discord.ui.button(label="Jäsen ✨", style=discord.ButtonStyle.success, custom_id="role_jasen_pysyva")
    async def jasen_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.muokkaa_roolia(interaction, "jasen_rooli_id")

    @discord.ui.button(label="Striimaaja 🎥", style=discord.ButtonStyle.primary, custom_id="role_striimaaja_pysyva")
    async def striimaaja_nappi(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.muokkaa_roolia(interaction, "striimaaja_rooli_id")

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def luo_kuva(self, user):
        """Generoi dynaamisen tervetulokuvan."""
        # Luodaan tausta (Discord Dark Theme harmaa)
        img = Image.new('RGBA', (600, 250), (43, 45, 49, 255))
        draw = ImageDraw.Draw(img)
        
        # Koristepalkki vasempaan reunaan
        draw.rectangle([0, 0, 15, 250], fill=(45, 85, 255, 255)) 

        # Ladataan avatar
        avatar_size = 140
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(user.display_avatar.with_size(256).url) as r:
                    if r.status == 200:
                        avatar_data = await r.read()
                        avatar = Image.open(io.BytesIO(avatar_data)).convert("RGBA").resize((avatar_size, avatar_size))
                        
                        # Pyöreä maski
                        mask = Image.new('L', (avatar_size, avatar_size), 0)
                        ImageDraw.Draw(mask).ellipse((0, 0, avatar_size, avatar_size), fill=255)
                        
                        img.paste(avatar, (40, 55), mask)
        except Exception as e:
            print(f"⚠️ Avatarin lataus epäonnistui: {e}")

        # Fonttien lataus
        font_dir = os.path.dirname(__file__)
        font_path = os.path.join(font_dir, "ARIAL.TTF")
        
        try:
            f_pieni = ImageFont.truetype(font_path, 22)
            f_iso = ImageFont.truetype(font_path, 45)
        except:
            f_pieni = f_iso = ImageFont.load_default()

        # Piirretään tekstit
        draw.text((200, 60), "TERVETULOA", font=f_pieni, fill=(45, 85, 255, 255))
        # Lyhennetään nimeä jos se on liian pitkä
        nimi = user.display_name.upper()
        if len(nimi) > 15: nimi = nimi[:12] + "..."
        draw.text((200, 95), nimi, font=f_iso, fill=(255, 255, 255, 255))
        draw.text((200, 160), f"Jäsen #{user.guild.member_count}", font=f_pieni, fill=(180, 180, 180, 255))

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return buf

    async def laheta_viesti(self, channel, user):
        """Koostaa ja lähettää tervetuloviestin."""
        async with channel.typing():
            kuva_buf = await self.luo_kuva(user)
            tiedosto = discord.File(fp=kuva_buf, filename="welcome.png")
            
            embed = discord.Embed(
                title=f"👋 Tervetuloa, {user.display_name}!",
                description=(
                    f"Hienoa saada sinut mukaan **{user.guild.name}**-palvelimelle! ✨\n"
                    "Lue säännöt ja nappaa alta itsellesi sopivat roolit."
                ),
                color=0x2d55ff
            )
            embed.set_image(url="attachment://welcome.png")
            
            await channel.send(content=user.mention, embed=embed, file=tiedosto, view=RooliPainikkeet())

    @commands.Cog.listener()
    async def on_member_join(self, member):
        # Haetaan kanava tietokannasta
        conf = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if conf and "tervetuloa_kanava_id" in conf:
            kanava = member.guild.get_channel(int(conf["tervetuloa_kanava_id"]))
            if kanava:
                await self.laheta_viesti(kanava, member)

    # --- KOMENNOT ---

    @app_commands.command(name="aseta_tervetuloa_kanava", description="📍 Kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id}, 
            {"$set": {"tervetuloa_kanava_id": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetuloviestit lähetetään jatkossa kanavalle {kanava.mention}", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa tervetuloviestin ulkoasua")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, interaction: discord.Interaction):
        await interaction.response.send_message("🛠️ Luodaan testiviesti...", ephemeral=True)
        await self.laheta_viesti(interaction.channel, interaction.user)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
    # Rekisteröidään näkymä jotta se säilyy bootissa (Persistent View)
    bot.add_view(RooliPainikkeet())
