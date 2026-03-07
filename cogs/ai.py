import discord
from discord import app_commands
from discord.ext import commands
from google import genai
import os

class AI(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        self.chat_sessions = {}

    @app_commands.command(name="kysy", description="💬 Kysy AI:lta (Muisti)")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        u_id = interaction.user.id
        if u_id not in self.chat_sessions: self.chat_sessions[u_id] = []
        self.chat_sessions[u_id].append(f"Käyttäjä: {kysymys}")
        context = "\n".join(self.chat_sessions[u_id][-6:])
        res = self.client.models.generate_content(model="gemini-2.0-flash", contents=f"Olet TeräsBot. Historia:\n{context}\nTeräsBot:")
        self.chat_sessions[u_id].append(f"TeräsBot: {res.text}")
        await interaction.followup.send(embed=discord.Embed(title="🤖 AI", description=res.text, color=0x00ffcc))

    @app_commands.command(name="tiivistä")
    async def summary(self, interaction: discord.Interaction):
        await interaction.response.defer()
        msgs = [f"{m.author.name}: {m.content}" async for m in interaction.channel.history(limit=25) if not m.author.bot]
        res = self.client.models.generate_content(model="gemini-2.0-flash", contents=f"Tiivistä keskustelu:\n{msgs}")
        await interaction.followup.send(embed=discord.Embed(title="📝 Tiivistelmä", description=res.text, color=0x3498db))

    @app_commands.command(name="nollaa_ai")
    async def reset(self, interaction: discord.Interaction):
        self.chat_sessions.pop(interaction.user.id, None)
        await interaction.response.send_message("🧹 Muisti tyhjennetty!", ephemeral=True)

async def setup(bot): await bot.add_cog(AI(bot))
