import discord
from discord import app_commands
from discord.ext import commands
import io, aiohttp, datetime
from PIL import Image, ImageDraw, ImageFont, ImageOps

class RooliPainikkeet(discord.ui.View):
    def __init__(self, jasen_id, stream_id):
        super().__init__(timeout=None)
        self.jasen_id = jasen_id
        self.stream_id = stream_id

    @discord.ui.button(label="Jäsen ✨", style=discord.ButtonStyle.success, custom_id="role_jasen_fixed")
    async def jasen(self, it, button):
        role = it.guild.get_role(self.jasen_id)
        if role:
            if role in it.user.roles:
                await it.user.remove_roles(role)
                await it.response.send_message(f"Poistettu: {role.name}", ephemeral=True)
            else:
                await it.user.add_roles(role)
                await it.response.send_message(f"Annettu: {role.name} ✨", ephemeral=True)

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        # KORJATTU: is not None
        if self.bot.config_col is not None:
            try:
                cursor = self.bot.config_col.find({"welcome_config": {"$exists": True}})
                async for config in cursor:
                    w = config["welcome_config"]
                    self.bot.add_view(RooliPainikkeet(w["member_role"], w["streamer_role"]))
                print("✅ Tervetulonapit alustettu.")
            except Exception as e:
                print(f"⚠️ Virhe alustuksessa: {e}")

    async def luo_kuva(self, member):
        width, height = 700, 300
        background = Image.new('RGBA', (width, height), (35, 36, 40, 255))
        draw = ImageDraw.Draw(background)
        
        try:
            avatar_url = member.display_avatar.with_format("png").url
            async with aiohttp.ClientSession() as session:
                async with session.get(avatar_url) as r:
                    avatar_bytes = await r.read()
            avatar = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA").resize((180, 180))
            mask = Image.new('L', (180, 180), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, 180, 180), fill=255)
            avatar.putalpha(mask)
            background.paste(avatar, (40, 60), avatar)
            draw.ellipse((35, 55, 225, 245), outline=(255, 255, 255), width=5)
        except: pass

        draw.text((260, 50), "TERVETULOA!", fill=(255, 255, 255))
        draw.text((260, 105), f"{member.name}", fill=(46, 204, 113))
        
        buf = io.BytesIO()
        background.save(buf, format="PNG")
        buf.seek(0)
        return buf

    @commands.Cog.listener()
    async def on_member_join(self, member):
        if self.bot.config_col is not None:
            config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
            if config and "welcome_config" in config:
                w = config["welcome_config"]
                chan = member.guild.get_channel(w["channel_id"])
                if chan:
                    kuva = await self.luo_kuva(member)
                    await chan.send(content=f"👋 Terve {member.mention}!", file=discord.File(kuva, "welcome.png"), view=RooliPainikkeet(w["member_role"], w["streamer_role"]))

    @app_commands.command(name="aseta_tervetuloa")
    @app_commands.checks.has_permissions(administrator=True)
    async def setup(self, it, kanava: discord.TextChannel, jasen: discord.Role, striimaaja: discord.Role):
        data = {"channel_id": kanava.id, "member_role": jasen.id, "streamer_role": striimaaja.id}
        await self.bot.config_col.update_one({"guild_id": it.guild.id}, {"$set": {"welcome_config": data}}, upsert=True)
        self.bot.add_view(RooliPainikkeet(jasen.id, striimaaja.id))
        await it.response.send_message("✅ Asetukset tallennettu!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
