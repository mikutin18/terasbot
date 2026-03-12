import discord
from discord import app_commands
from discord.ext import commands
import io, aiohttp, os
from PIL import Image, ImageDraw, ImageFont

class RooliPainikkeet(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Jäsen ✨", style=discord.ButtonStyle.success, custom_id="role_jasen")
    async def jasen(self, interaction, button):
        conf = await interaction.client.config_col.find_one({"guild_id": interaction.guild_id})
        role = interaction.guild.get_role(int(conf["jasen_rooli_id"])) if conf else None
        if role:
            await interaction.user.add_roles(role)
            await interaction.response.send_message("Rooli annettu!", ephemeral=True)

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def luo_kuva(self, user):
        img = Image.new('RGBA', (600, 250), (43, 45, 49, 255))
        draw = ImageDraw.Draw(img)
        # (Tähän tulee kuvan piirto kuten aiemmin...)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return buf

    @commands.Cog.listener()
    async def on_member_join(self, member):
        conf = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if conf and "tervetuloa_kanava_id" in conf:
            ch = member.guild.get_channel(int(conf["tervetuloa_kanava_id"]))
            if ch:
                kuva = await self.luo_kuva(member)
                file = discord.File(kuva, "welcome.png")
                await ch.send(file=file, view=RooliPainikkeet())

async def setup(bot):
    await bot.add_cog(Welcome(bot))
    bot.add_view(RooliPainikkeet())
