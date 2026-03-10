import discord
from discord import app_commands
from discord.ext import commands
from PIL import Image, ImageDraw, ImageOps
import io
import aiohttp

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="wanted", description="Etsintäkuuluta käyttäjä!")
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member = None):
        target = kayttaja or interaction.user
        await interaction.response.defer()
        
        async with aiohttp.ClientSession() as session:
            async with session.get(str(target.display_avatar.url)) as resp:
                avatar_bytes = io.BytesIO(await resp.read())
        
        # Luodaan wanted-kuva (tämä olettaa että sinulla on wanted.png assets-kansioissa tai tekee perusversion)
        avatar = Image.open(avatar_bytes).resize((400, 400))
        # Tähän voi lisätä koodia joka liittää avataren wanted-pohjaan
        output = io.BytesIO()
        avatar.save(output, format="PNG")
        output.seek(0)
        await interaction.followup.send(file=discord.File(output, "wanted.png"))

    @app_commands.command(name="vankila", description="Heitä käyttäjä kiven sisään")
    async def vankila(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"🔒 {kayttaja.mention} on heitetty vankilaan! Syy: Yleinen häiriökäyttäytyminen.")

    @app_commands.command(name="tyhjenna", description="Poista viestejä")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"🧹 Poistettu {len(deleted)} viestiä.")

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
