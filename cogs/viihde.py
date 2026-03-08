import discord
from discord import app_commands
from discord.ext import commands
import random
import aiohttp
import os
from google import genai

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.weather_api_key = os.getenv("OPENWEATHER_API_KEY")
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    # --- OIKEA SÄÄKOMENTO ---
    @app_commands.command(name="sää", description="☀️ Hae paikkakunnan reaaliaikainen sää")
    async def weather(self, interaction: discord.Interaction, paikkakunta: str):
        if not self.weather_api_key:
            return await interaction.response.send_message("❌ Sääpalvelun API-avain puuttuu!")

        await interaction.response.defer()
        url = f"http://api.openweathermap.org/data/2.5/weather?q={paikkakunta}&appid={self.weather_api_key}&units=metric&lang=fi"

        async with aiohttp.ClientSession() as s:
            async with s.get(url) as r:
                if r.status == 200:
                    data = await r.json()
                    temp = round(data['main']['temp'], 1)
                    kuvaus = data['weather'][0]['description'].capitalize()
                    kaupunki = data['name']
                    ikonikoodi = data['weather'][0]['icon']
                    
                    embed = discord.Embed(title=f"🌡️ Sää: {kaupunki}", description=f"**{kuvaus}**", color=0x3498db)
                    embed.set_thumbnail(url=f"http://openweathermap.org/img/wn/{ikonikoodi}@2x.png")
                    embed.add_field(name="Lämpötila", value=f"**{temp}°C**", inline=True)
                    embed.add_field(name="Tuuli", value=f"{data['wind']['speed']} m/s", inline=True)
                    embed.set_footer(text="Lähde: OpenWeatherMap")
                    await interaction.followup.send(embed=embed)
                else:
                    await interaction.followup.send(f"❌ Paikkakuntaa **{paikkakunta}** ei löytynyt.")

    # --- AI-VIIHDE ---
    @app_commands.command(name="vitsi", description="🤣 Pyydä tekoälyä kertomaan vitsi")
    async def joke(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        response = self.client.models.generate_content(model="gemini-1.5-flash", contents="Kerro hauska suomenkielinen vitsi.")
        await interaction.followup.send(f"🤣 {response.text}")

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa")
    async def dice(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🎲 Sait luvun: **{random.randint(1,6)}**")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
