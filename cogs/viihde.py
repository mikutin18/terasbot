import discord
from discord import app_commands
from discord.ext import commands
import random
import aiohttp
import os

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Hae API-avain ympäristömuuttujista
        self.weather_api_key = os.getenv("OPENWEATHER_API_KEY")

    @app_commands.command(name="sää", description="☀️ Hae paikkakunnan reaaliaikainen sää")
    async def weather(self, interaction: discord.Interaction, paikkakunta: str):
        if not self.weather_api_key:
            return await interaction.response.send_message("❌ Sääpalvelun API-avain puuttuu botin asetuksista!")

        # Näytetään "TeräsBot miettii..." latausviesti
        await interaction.response.defer()
        
        # Rakennetaan hakuosoite (yksiköt metrisiä, kieli suomi)
        url = f"http://api.openweathermap.org/data/2.5/weather?q={paikkakunta}&appid={self.weather_api_key}&units=metric&lang=fi"

        async with aiohttp.ClientSession() as s:
            async with s.get(url) as r:
                if r.status == 200:
                    data = await r.json()
                    
                    # Poimitaan tiedot JSON-vastauksesta
                    temp = round(data['main']['temp'], 1)
                    tuntuu = round(data['main']['feels_like'], 1)
                    kuvaus = data['weather'][0]['description'].capitalize()
                    kosteus = data['main']['humidity']
                    tuuli = data['wind']['speed']
                    kaupunki = data['name']
                    
                    # Sää-ikoni
                    ikonikoodi = data['weather'][0]['icon']
                    ikoni_url = f"http://openweathermap.org/img/wn/{ikonikoodi}@2x.png"

                    # Luodaan tyylikäs Embed-viesti
                    embed = discord.Embed(
                        title=f"🌡️ Sää: {kaupunki}",
                        description=f"**{kuvaus}**",
                        color=0x3498db
                    )
                    embed.set_thumbnail(url=ikoni_url)
                    embed.add_field(name="Lämpötila", value=f"**{temp}°C**", inline=True)
                    embed.add_field(name="Tuntuu kuin", value=f"{tuntuu}°C", inline=True)
                    embed.add_field(name="Tuuli", value=f"{tuuli} m/s", inline=True)
                    embed.add_field(name="Ilmankosteus", value=f"{kosteus}%", inline=True)
                    embed.set_footer(text="Lähde: OpenWeatherMap")

                    await interaction.followup.send(embed=embed)
                else:
                    await interaction.followup.send(f"❌ Paikkakuntaa **{paikkakunta}** ei löytynyt.")

    # --- MUUT VIIHDEKOMENNOT ---
    @app_commands.command(name="noppa", description="🎲 Heitä noppaa")
    async def dice(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🎲 Sait luvun: **{random.randint(1,6)}**")

    @app_commands.command(name="kolikko", description="🪙 Heitä kolikkoa")
    async def coin(self, interaction: discord.Interaction):
        tulos = random.choice(['Kruuna', 'Klaava'])
        await interaction.response.send_message(f"🪙 **{tulos}**!")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
