import discord
from discord import app_commands
from discord.ext import commands
from google import genai  # Uusi standardi
import os
import random

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Alustetaan uusi Gemini-asiakas
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    @app_commands.command(name="vitsi", description="🤣 Pyydä TeräsBottia kertomaan vitsi (AI)")
    async def kerro_vitsi(self, interaction: discord.Interaction):
        await interaction.response.defer() # AI voi olla hidas, joten "odotetaan"
        
        try:
            ai_tyylit = ["huono puujalkavitsi", "ironinen vitsi", "nörttivitsi", "isivitsi"]
            prompt = f"Kerro yksi lyhyt {random.choice(ai_tyylit)} suomeksi. Vain vitsi, ei muuta tekstiä."
            
            # Uuden kirjaston mukainen kutsu
            response = self.client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt
            )
            
            await interaction.followup.send(f"**TeräsBotin huumorinurkka:**\n{response.text}")
        except Exception as e:
            await interaction.followup.send(f"❌ Vitsivarasto on jumissa: {e}")

    @app_commands.command(name="ennustus", description="🔮 TeräsBot ennustaa tulevaisuutesi (AI)")
    async def ennusta(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        try:
            prompt = f"Käyttäjä kysyi: '{kysymys}'. Anna lyhyt, mystinen ja hieman humoristinen ennustus suomeksi."
            
            response = self.client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt
            )
            
            embed = discord.Embed(title="🔮 Kristallipallo sanoo...", description=response.text, color=0x9b59b6)
            embed.set_footer(text=f"Kysymys: {kysymys}")
            await interaction.followup.send(embed=embed)
        except Exception as e:
            await interaction.followup.send(f"❌ Kristallipallo särkyi: {e}")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
