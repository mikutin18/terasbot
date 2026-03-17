import discord
from discord import app_commands
from discord.ext import commands
import io, aiohttp, datetime
from PIL import Image, ImageDraw, ImageFont

class RooliPainikkeet(discord.ui.View):
    def __init__(self, jasen_id, stream_id):
        super().__init__(timeout=None)
        self.jasen_id = jasen_id
        self.stream_id = stream_id

    @discord.ui.button(label="Jäsen ✨", style=discord.ButtonStyle.success, custom_id="role_jasen_fixed")
    async def jasen(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = interaction.guild.get_role(self.jasen_id)
        if not role: 
            return await interaction.response.send_message("❌ Jäsen-roolia ei löydy! Tarkista asetukset.", ephemeral=True)
        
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
            return await interaction.response.send_message("❌ Striimaaja-roolia ei löydy! Tarkista asetukset.", ephemeral=True)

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
        """Lataa painikkeet takaisin muistiin botin käynnistyessä."""
        if hasattr(self.bot, 'config_col') and self.bot.config_col is not None:
            try:
                cursor = self.bot.config_col.find({"welcome_config": {"$exists": True}})
                async for config in cursor:
                    w = config["welcome_config"]
                    self.bot.add_view(RooliPainikkeet(w["member_role"], w["streamer_role"]))
                print("✅ Tervetulonapit ladattu tietokannasta muistiin.")
            except Exception as e:
                print(f"⚠️ Virhe painikkeiden latauksessa: {e}")

    async def luo_kuva(self, member):
        """Luo kustomoidun tervetulokuvan dynaamisesti."""
        width, height = 700, 250
        background = Image.new('RGBA', (width, height), (47, 49, 54, 255))
        draw = ImageDraw.Draw(background)
        
        # Avatarin haku ja käsittely
        try:
            avatar_url = member.display_avatar.with_format("png").url
            async with aiohttp.ClientSession() as session:
                async with session.get(avatar_url) as r:
                    if r.status == 200:
                        avatar_bytes = await r.read()
                        avatar = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA").resize((160, 160))
                        mask = Image.new('L', (160, 160), 0)
                        ImageDraw.Draw(mask).ellipse((0, 0, 160, 160), fill=255)
                        background.paste(avatar, (45, 45), mask)
                        # Vihreä reunus avatarille
                        draw.ellipse((40, 40, 210, 210), outline=(46, 204, 113), width=5)
        except Exception as e:
            print(f"Virhe kuvan avatar-prosessissa: {e}")

        # Tekstien piirtäminen (käytetään oletusfonttia jos muuta ei ole)
        try:
            draw.text((250, 60), "TERVETULOA!", fill=(255, 255, 255))
            draw.text((250, 110), f"{member.name}", fill=(46, 204, 113))
            draw.text((250, 160), f"Jäsen #{len(member.guild.members)}", fill=(185, 187, 190))
        except Exception as e:
            print(f"Virhe tekstin piirtämisessä: {e}")
        
        buf = io.BytesIO()
        background.save(buf, format="PNG")
        buf.seek(0)
        return buf

    async def laheta_tervetuloa(self, member, guild):
        """Yhteinen logiikka viestin lähettämiseen."""
        if not hasattr(self.bot, 'config_col') or self.bot.config_col is None:
            return None, None, None, None

        config = await self.bot.config_col.find_one({"guild_id": guild.id})
        if config and "welcome_config" in config:
            w = config["welcome_config"]
            chan = guild.get_channel(int(w["channel_id"]))
            if chan:
                kuva_buf = await self.luo_kuva(member)
                file = discord.File(kuva_buf, filename="welcome.png")
                
                embed = discord.Embed(
                    title=f"Uusi saapuja! ✨",
                    description=f"Tervetuloa palvelimelle **{guild.name}**, {member.mention}!\n\nValitse roolisi alta olevilla painikkeilla.",
                    color=0x2ecc71,
                    timestamp=datetime.datetime.now()
                )
                embed.set_image(url="attachment://welcome.png")
                return chan, file, embed, RooliPainikkeet(w["member_role"], w["streamer_role"])
        return None, None, None, None

    @commands.Cog.listener()
    async def on_member_join(self, member):
        chan, file, embed, view = await self.laheta_tervetuloa(member, member.guild)
        if chan:
            await chan.send(content=f"👋 Terve {member.mention}!", file=file, embed=embed, view=view)

    @app_commands.command(name="testaa_tervetuloa", description="🧪 Testaa miltä tervetuloviesti näyttää")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        chan, file, embed, view = await self.laheta_tervetuloa(interaction.user, interaction.guild)
        
        if chan:
            await chan.send(content=f"🧪 **TESTI:** Tältä automaattinen tervetuloviesti näyttää:", file=file, embed=embed, view=view)
            await interaction.followup.send("✅ Testiviesti lähetetty määritetylle kanavalle!", ephemeral=True)
        else:
            await interaction.followup.send("❌ Asetuksia ei löytynyt tai tietokantaan ei saada yhteyttä. Aja ensin `/aseta_tervetuloa`.", ephemeral=True)

    @app_commands.command(name="aseta_tervetuloa", description="⚙️ Määritä tervetulokanava ja annettavat roolit")
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel, jasen: discord.Role, striimaaja: discord.Role):
        data = {
            "channel_id": str(kanava.id), 
            "member_role": jasen.id, 
            "streamer_role": striimaaja.id
        }
        
        if hasattr(self.bot, 'config_col') and self.bot.config_col is not None:
            await self.bot.config_col.update_one(
                {"guild_id": interaction.guild.id}, 
                {"$set": {"welcome_config": data}}, 
                upsert=True
            )
            self.bot.add_view(RooliPainikkeet(jasen.id, striimaaja.id))
            await interaction.response.send_message(f"✅ Tervetuloasetukset tallennettu onnistuneesti kanavalle {kanava.mention}!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Tietokantayhteyttä ei löydy. Tarkista botin käynnistysloki.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
