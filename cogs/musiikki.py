import discord
from discord import app_commands
from discord.ext import commands

class Musiikki(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="soita", description="🎵 Toista musiikkia hakusanalla tai linkillä")
    async def play(self, interaction: discord.Interaction, haku: str):
        await interaction.response.send_message(f"🔍 Etsitään ja soitetaan: **{haku}**")

    @app_commands.command(name="pysäytä", description="🛑 Lopeta musiikki ja poistu kanavalta")
    async def stop(self, interaction: discord.Interaction):
        await interaction.response.send_message("🛑 Musiikki pysäytetty ja botti poistunut kanavalta.")

    @app_commands.command(name="jono", description="📜 Näytä nykyinen musiikkijono")
    async def queue(self, interaction: discord.Interaction):
        await interaction.response.send_message("📜 Musiikkijono on tyhjä.")

    @app_commands.command(name="ohita", description="⏭️ Ohita nykyinen kappale")
    async def skip(self, interaction: discord.Interaction):
        await interaction.response.send_message("⏭️ Kappale ohitettu.")

    @app_commands.command(name="tauko", description="⏸️ Laita musiikki tauolle")
    async def pause(self, interaction: discord.Interaction):
        await interaction.response.send_message("⏸️ Musiikki asetettu tauolle.")

    @app_commands.command(name="jatka", description="▶️ Jatka musiikin toistoa")
    async def resume(self, interaction: discord.Interaction):
        await interaction.response.send_message("▶️ Musiikki jatkuu!")

    @app_commands.command(name="tyhjenna_jono", description="🗑️ Tyhjennä koko musiikkijono")
    async def clear_queue(self, interaction: discord.Interaction):
        await interaction.response.send_message("🗑️ Jono tyhjennetty.")

    @app_commands.command(name="voimakkuus", description="🔊 Säädä äänenvoimakkuutta (0-100)")
    async def volume(self, interaction: discord.Interaction, taso: int):
        if 0 <= taso <= 100:
            await interaction.response.send_message(f"🔊 Äänenvoimakkuus: **{taso}%**")
        else:
            await interaction.response.send_message("❌ Anna luku väliltä 0-100.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Musiikki(bot))
