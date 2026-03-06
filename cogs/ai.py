import discord
from discord import app_commands
from discord.ext import commands
import os
from google import genai # Päivitetty uuteen kirjastoon

class AI(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Alustetaan uusi client
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    @app_commands.command(name="tiivistä", description="🤖 Tiivistä edelliset viestit tekoälyllä")
    async def summarize(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=False)
        
        messages = []
        async for msg in interaction.channel.history(limit=20):
            if not msg.author.bot:
                messages.append(f"{msg.author.display_name}: {msg.content}")
        
        if not messages:
            return await interaction.followup.send("❌ En löytänyt viestejä tiivistettäväksi.")

        prompt = "Tiivistä seuraava keskustelu lyhyesti suomeksi:\n" + "\n".join(reversed(messages))
        
        try:
            # Uusi tapa kutsua Geminiä
            response = self.client.models.generate_content(
                model="gemini-2.0-flash", 
                contents=prompt
            )
            await interaction.followup.send(f"🤖 **Tiivistelmä:**\n{response.text}")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe tekoälypalvelussa: {e}")

async def setup(bot):
    await bot.add_cog(AI(bot))
