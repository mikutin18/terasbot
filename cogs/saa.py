import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class Saa(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.api_key = os.getenv("OPENWEATHER_API_KEY")

    async def hae_ai_kommentti(self, kaupunki, temp, kuvaus):
        """Pyytää Geminiltä hauskan sääraportin."""
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = (f"Toimi sääprofeettana. Kaupunki: {kaupunki}, lämpötila: {temp}°C, kuvaus: {kuvaus}. "
                          f"Kirjoita yksi lyhyt, ytimekäs ja hauska suomenkielinen kommentti säästä ja "
                          f"mitä kannattaisi laittaa päälle. Käytä emojeita.")
                
                response = self.bot.ai.models.generate_content(
                    model=self.bot.ai_malli, 
                    contents=prompt
                )
                return response.text.strip()
            except:
                pass
        return "Sää on mitä on, katso ikkunasta ulos. ¯\\_(ツ)_/¯"

    @app_commands.command(name="sää", description="Tarkista sää ja AI:n pukeutumisneuvot")
    async def saa(self, interaction: discord.Interaction, paikkakunta: str):
        await interaction.response.defer()

        if not self.api_key:
            return await interaction.followup.send("❌ OpenWeather API-avain puuttuu muuttujista!")

        url = f"http://api.openweathermap.org/data/2.5/weather?q={paikkakunta}&appid={self.api_key}&units=metric&lang=fi"

        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return await interaction.followup.send(f"❌ Paikkakuntaa '{paikkakunta}' osattu hakea. Tarkista kirjoitusasu.")
                
                data = await resp.json()
                
                nimi = data['name']
                temp = round(data['main']['temp'], 1)
                tuntuu = round(data['main']['feels_like'], 1)
                kuvaus = data['weather'][0]['description'].capitalize()
                ikoni = data['weather'][0]['icon']
                tuuli = data['wind']['speed']

                # Haetaan Geminin analyysi
                ai_vastaus = await self.hae_ai_kommentti(nimi, temp, kuvaus)

                embed = discord.Embed(
                    title=f"Sää: {nimi}",
                    description=f"**{ai_vastaus}**",
                    color=0x3498db
                )
                
                embed.set_thumbnail(url=f"http://openweathermap.org/img/wn/{ikoni}@2x.png")
                embed.add_field(name="Lämpötila", value=f"🌡️ {temp}°C", inline=True)
                embed.add_field(name="Tuntuu kuin", value=f"🧥 {tuntuu}°C", inline=True)
                embed.add_field(name="Tilanne", value=f"☁️ {kuvaus}", inline=True)
                embed.add_field(name="Tuuli", value=f"💨 {tuuli} m/s", inline=True)
                
                embed.set_footer(text="Data: OpenWeatherMap | TeräsBot AI")
                
                await interaction.followup.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Saa(bot))
