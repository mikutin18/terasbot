import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import feedparser
from datetime import datetime

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # ☀️ SÄÄKOMENTO (Open-Meteo API)
    @app_commands.command(name="sää", description="🌤️ Tarkista nykyinen sää ja ennuste")
    async def weather(self, interaction: discord.Interaction, kaupunki: str):
        await interaction.response.defer()
        
        # 1. Haetaan koordinaatit kaupungin nimen perusteella
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={kaupunki}&count=1&language=fi&format=json"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(geo_url) as resp:
                geo_data = await resp.json()
                
                if not geo_data.get('results'):
                    return await interaction.followup.send(f"❌ Kaupunkia **{kaupunki}** ne löytynyt.")
                
                res = geo_data['results'][0]
                lat, lon = res['latitude'], res['longitude']
                nimi = res['name']

            # 2. Haetaan varsinaiset säätiedot
            weather_url = f"https://api.open-meteo.com/current_weather=true&latitude={lat}&longitude={lon}&current_weather=true"
            async with session.get(weather_url) as resp:
                w_data = await resp.json()
                current = w_data['current_weather']
                temp = current['temperature']
                wind = current['windspeed']

                embed = discord.Embed(
                    title=f"🌤️ Sää: {nimi}",
                    description=f"Tämänhetkinen sää kohteessa {nimi}.",
                    color=0x3498db,
                    timestamp=datetime.utcnow()
                )
                embed.add_field(name="Lämpötila", value=f"**{temp}°C**", inline=True)
                embed.add_field(name="Tuuli", value=f"**{wind} m/s**", inline=True)
                embed.set_footer(text="Lähde: Open-Meteo")
                
                await interaction.followup.send(embed=embed)

    # 🗞️ UUTISKOMENTO (Yle RSS)
    @app_commands.command(name="uutiset", description="🗞️ Lue tuoreimmat uutisotsikot")
    async def news(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # Ylen pääuutisten RSS-syöte
        url = "https://yle.fi/uutiset/rss/paauutiset.rss"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                text = await resp.read()
                feed = feedparser.parse(text)
                
                if not feed.entries:
                    return await interaction.followup.send("❌ Uutisia ei voitu hakea juuri nyt.")

                embed = discord.Embed(
                    title="🗞️ Tuoreimmat uutiset (Yle)",
                    color=0x2b2d31,
                    timestamp=datetime.utcnow()
                )
                
                # Listataan 5 tuoreinta uutista
                for entry in feed.entries[:5]:
                    embed.add_field(
                        name=entry.title,
                        value=f"[Lue uutinen tästä]({entry.link})",
                        inline=False
                    )
                
                await interaction.followup.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Info(bot))
