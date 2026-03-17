import discord
from discord import app_commands
from discord.ext import commands
import io, aiohttp, datetime
from PIL import Image, ImageDraw, ImageFont

class RooliPainikkeet(discord.ui.View):
    def __init__(self, jasen_id, stream_id):
        # timeout=None varmistaa, että napit toimivat ikuisesti (persistent view)
        super().__init__(timeout=None)
        self.jasen_id = jasen_id
        self.stream_id = stream_id

    @discord.ui.button(label="Jäsen ✨", style=discord.ButtonStyle.success, custom_id="role_jasen_fixed")
    async def jasen(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = interaction.guild.get_role(self.jasen_id)
        if not role:
            return await interaction.response.send_message("❌ Roolia ei löydy!", ephemeral=True)
            
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"Poistettu rooli: **{role.name}**", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"Annettu rooli: **{role.name}** ✨", ephemeral=True)

    @discord.ui.button(label="Striimaaja 🎥", style=discord.ButtonStyle.primary, custom_id="role_streamer_fixed")
    async def striimaaja(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = interaction.guild.get_role(self.stream_id)
        if not role:
            return await interaction.response.send_message("❌ Roolia ei löydy!", ephemeral=True)

        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"Poistettu rooli: **{role.name}**", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"Annettu rooli: **{role.name}** 🎥", ephemeral=True)

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        """Alustaa napit uudelleen, kun botti käynnistyy."""
        if hasattr(self.bot, 'config_col') and self.bot.config_col is not None:
            try:
                # Etsitään kaikki killat, joilla on tervetuloasetukset
                cursor = self.bot.config_col.find({"welcome_config": {"$exists": True}})
                async for config in cursor:
                    w = config["welcome_config"]
                    self.bot.add_view(RooliPainikkeet(w["member_role"], w["streamer_role"]))
                print("✅ Tervetulonapit alustettu tietokannasta.")
            except Exception as e:
                print(f"⚠️ Virhe tervetulonappien alustuksessa: {e}")

    async def luo_kuva(self, member):
        """Luo kustomoidun tervetulokuvan."""
        width, height = 700, 250
        # Taustaväri (Tumma harmaa/Discord tyyli)
        background = Image.new('RGBA', (width, height), (47, 49, 54, 255))
        draw = ImageDraw.Draw(background)
        
        try:
            # Lataa käyttäjän avatar
            avatar_url = member.display_avatar.with_format("png").url
            async with aiohttp.ClientSession() as session:
                async with session.get(avatar_url) as r:
                    if r.status == 200:
                        avatar_bytes = await r.read()
                        avatar = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA").resize((150, 150))
                        
                        # Tee pyöreä maski avatarille
                        mask = Image.new('L', (150, 150), 0)
                        draw_mask = ImageDraw.Draw(mask)
                        draw_mask.ellipse((0, 0, 150, 150), fill=255)
                        
                        # Liitä avatar taustaan
                        background.paste(avatar, (50, 50), mask)
                        # Reunus avatarille
                        draw.ellipse((45, 45, 205, 205), outline=(46, 204, 113), width=4)
        except Exception as e:
            print(f"Kuvan luontivirhe (Avatar): {e}")

        # Tekstien asettelu (Huom: voit lisätä Font-tiedoston polun jos sinulla on .ttf tiedosto)
        draw.text((250, 70), "TERVETULOA!", fill=(255, 255, 255))
        draw.text((250, 120), f"{member.name}", fill=(46, 204, 113))
        draw.text((250, 160), f"Jäsen #{len(member.guild.members)}", fill=(185, 187, 190))
        
        buf = io.BytesIO()
        background.save(buf, format="PNG")
        buf.seek(0)
        return buf

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Suoritetaan kun uusi jäsen liittyy."""
        if hasattr(self.bot, 'config_col') and self.bot.config_col is not None:
            config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
            
            if config and "welcome_config" in config:
                w = config["welcome_config"]
                chan = member.guild.get_channel(w["channel_id"])
                
                if chan:
                    # Luo kuva ja Embed
                    kuva_buf = await self.luo_kuva(member)
                    file = discord.File(kuva_buf, filename="welcome.png")
                    
                    embed = discord.Embed(
                        title=f"Uusi jäsen saapui! ✨",
                        description=f"Tervetuloa palvelimelle **{member.guild.name}**, {member.mention}!\n\nMuista ottaa itsellesi roolit alta.",
                        color=0x2ecc71,
                        timestamp=datetime.datetime.now()
                    )
                    embed.set_image(url="attachment://welcome.png")
                    embed.set_footer(text=f"ID: {member.id}")

                    await chan.send(
                        content=f"👋 Terve {member.mention}!", 
                        file=file, 
                        embed=embed, 
                        view=RooliPainikkeet(w["member_role"], w["streamer_role"])
                    )

    @app_commands.command(name="aseta_tervetuloa", description="⚙️ Aseta tervetulokanava ja roolinapit")
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel, jasen_rooli: discord.Role, striimaaja_rooli: discord.Role):
        """Tallentaa tervetuloasetukset tietokantaan."""
        data = {
            "channel_id": kanava.id, 
            "member_role": jasen_rooli.id, 
            "streamer_role": striimaaja_rooli.id
        }
        
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"welcome_config": data}}, 
            upsert=True
        )
        
        # Lisätään näkymä heti botin muistiin
        self.bot.add_view(RooliPainikkeet(jasen_rooli.id, striimaaja_rooli.id))
        
        await interaction.response.send_message(
            f"✅ Tervetuloasetukset tallennettu!\n📍 Kanava: {kanava.mention}\n✨ Roolit: {jasen_rooli.name}, {striimaaja_rooli.name}", 
            ephemeral=True
        )

async def setup(bot):
    await bot.add_cog(Welcome(bot))
