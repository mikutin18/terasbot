import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class Saa(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.api_key = os.getenv("OPENWEATHER_API_KEY")
        self.groq_key = os.getenv("GROQ_API_KEY") # Uusi muuttuja Groqia varten
        self.groq_url = "https://api.groq.com/openai/v1/chat/completions"

    async def hae_ai_kommentti(self, kaupunki, temp, kuvaus, tuntuu, tuuli):
        """Pyytää Groqilta hauskan sääraportin ja pukeutumisvinkin."""
        if not self.groq_key:
            return "Sää on mitä on, katso ikkunasta ulos. ¯\\_(ツ)_/¯"

        try:
            prompt = (f"Toimi sääprofeettana. Kaupunki: {kaupunki}, lämpötila: {temp}°C, "
                      f"tuntuu kuin: {tuntuu}°C, kuvaus: {kuvaus}, tuuli: {tuuli} m/s. "
                      f"Kirjoita yksi erittäin lyhyt, rento ja hauska suomenkielinen kommentti "
                      f"pukeutumisesta. Käytä emojeita.")
            
            payload = {
                "model": "llama-3.1-8b-instant",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.8
            }
            headers = {"Authorization": f"Bearer {self.groq_key.strip()}"}

            async with aiohttp.ClientSession() as session:
                async with session.post(self.groq_url, json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content'].strip()
        except Exception as e:
            print(f"DEBUG AI SÄÄ VIRHE: {e}")
        
        return "Pue jotain päälle, ettet jäädy! ❄️"

    @app_commands.command(name="sää", description="Tarkista sää ja AI:n pukeutumisneuvot")
    async def saa(self, interaction: discord.Interaction, paikkakunta: str):
        await interaction.response.defer()

        if not self.api_key:
            return await interaction.followup.send("❌ OpenWeather API-avain puuttuu!")

        url = f"http://api.openweathermap.org/data/2.5/weather?q={paikkakunta}&appid={self.api_key}&units=metric&lang=fi"

        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return await interaction.followup.send(f"❌ Paikkakuntaa '{paikkakunta}' ei löytynyt.")
                
                data = await resp.json()
                nimi = data['name']
                temp = round(data['main']['temp'], 1)
                tuntuu = round(data['main']['feels_like'], 1)
                kuvaus = data['weather'][0]['description'].capitalize()
                ikoni = data['weather'][0]['icon']
                tuuli = data['wind']['speed']

                # Haetaan Groqin analyysi (välitetään enemmän tietoa parempaa vinkkiä varten)
                ai_vastaus = await self.hae_ai_kommentti(nimi, temp, kuvaus, tuntuu, tuuli)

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
