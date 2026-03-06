import discord
from discord import app_commands
from discord.ext import commands
from google import genai
import os

class AI(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    @app_commands.command(name="kysy", description="💬 Kysy tekoälyltä mitä tahansa")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        res = self.client.models.generate_content(model="gemini-2.0-flash", contents=kysymys)
        
        view = discord.ui.View()
        btn = discord.ui.Button(label="Kerro lisää", style=discord.ButtonStyle.primary)
        async def callback(i):
            await i.response.send_message("💡 Syvennetään vastausta...", ephemeral=True)
        btn.callback = callback
        view.add_item(btn)

        await interaction.followup.send(f"🤖 **Vastaus:**\n{res.text}", view=view)

    @app_commands.command(name="tiivistä", description="🤖 Tiivistä keskustelu")
    async def summarize(self, interaction: discord.Interaction):
        await interaction.response.defer()
        messages = [f"{m.author.name}: {m.content}" async for m in interaction.channel.history(limit=20) if not m.author.bot]
        res = self.client.models.generate_content(model="gemini-2.0-flash", contents=f"Tiivistä:\n{messages}")
        await interaction.followup.send(f"🤖 **Tiivistelmä:**\n{res.text}")

async def setup(bot):
    await bot.add_cog(AI(bot))
