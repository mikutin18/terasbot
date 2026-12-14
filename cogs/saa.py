# -*- coding: utf-8 -*-
import unicodedata
import discord
from discord import app_commands
from discord.ext import commands

# WMO-sääkoodien käännökset ja ikonit
WMO_KOODIT = {
    0: ("Selkeää", "☀️"),
    1: ("Melko selkeää", "🌤️"),
    2: ("Puolipilvistä", "⛅"),
    3: ("Pilvistä", "☁️"),
    45: ("Sumua", "🌫️"),
    48: ("Huurresumua", "🌫️"),
    51: ("Kevyttä tihkusadetta", "🌧️"),
    53: ("Tihkusadetta", "🌧️"),
    55: ("Tiheää tihkusadetta", "🌧️"),
    61: ("Kevyttä vesisadetta", "🌧️"),
    63: ("Vesisadetta", "🌧️"),
    65: ("Runsaasti vesisadetta", "🌧️"),
    71: ("Kevyttä lumisadetta", "🌨️"),
    73: ("Lumisadetta", "❄️"),
    75: ("Runsasta lumisadetta", "❄️"),
    77: ("Lumisäteitä / Raekuroja", "❄️"),
    80: ("Kevyitä kuurosateita", "🌦️"),
    81: ("Kuurosateita", "🌦️"),
    82: ("Rankkaa kuurosadetta", "🌧️"),
    85: ("Lumi- / Räntäkuuroja", "🌨️"),
    86: ("Raskaita lumikuuroja", "🌨️"),
    95: ("Ukkosta", "🌩️"),
    96: ("Ukkosta ja raekuuroja", "🌩️"),
    99: ("Raskasta ukkosta ja raekuuroja", "🌩️"),
}

# Kovakoodatut erikoiskohteet, joita ulkoiset rajapinnat eivät tunne
ERIKOISKOHTEET = {
    "äteritsiputeritsipuolilautatsijänkä": {
        "latitude": 67.2967,  # Savukosken alueen koordinaatit / suon likimääräinen sijainti
        "longitude": 28.1556,
        "name": "Äteritsiputeritsipuolilautatsijänkä",
        "country": "Suomi"
    }
}

class Saa(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.CommandOnCooldown):
            await interaction.response.send_message(
                f"⏳ Ota rauhassa! Sääkomento on jäähyllä. Yritä uudelleen **{error.retry_after:.1f}** sekunnin kuluttua.", 
                ephemeral=True
            )
        else:
            print(f"Virhe komennossa: {error}")

    @app_commands.command(name="saa", description="Hae kaupungin, suon tai muun kohteen nykyinen sää ja ennuste")
    @app_commands.describe(kohde="Kaupungin, kylän tai suon nimi (valinnainen, oletuksena Kouvola)")
    @app_commands.checks.cooldown(1, 10.0, key=lambda i: i.user.id)
    async def saa(self, interaction: discord.Interaction, kohde: str = None):
        
        if not kohde:
            kohde = "Kouvola"

        await interaction.response.defer()

        # Normalisoidaan ääkköset ja merkit, ja muutetaan pieniksi vertailua varten
        puhdas_kohde = unicodedata.normalize('NFC', kohde).strip()
        avain = puhdas_kohde.lower().replace('ā', 'ä').replace('ē', 'e').replace('ī', 'i').replace('ō', 'o').replace('ū', 'u')

        session = getattr(self.bot, "aiohttp_session", None)
        ctx_managed = False

        if not session:
            import aiohttp
            session = aiohttp.ClientSession()
            ctx_managed = True

        try:
            # Tarkistetaan ensin löytyykö kohde suoraan erikoiskohteista
            if avain in ERIKOISKOHTEET:
                paikka = ERIKOISKOHTEET[avain]
                lat = paikka["latitude"]
                lon = paikka["longitude"]
                maa = paikka.get("country", "")
            else:
                # 1. HAKU: Muutetaan paikan/suon nimi koordinaateiksi (Geocoding API)
                geo_url = "https://geocoding-api.open-meteo.com/v1/search"
                geo_params = {
                    "name": puhdas_kohde,
                    "count": 1,
                    "language": "fi",
                    "format": "json"
                }

                async with session.get(geo_url, params=geo_params) as resp:
                    if resp.status != 200:
                        return await interaction.followup.send("❌ Virhe paikkatietoja haettaessa.")
                    
                    geo_data = await resp.json()
                    results = geo_data.get("results")
                    
                    if not results:
                        return await interaction.followup.send(f"❌ Kohdetta tai suota `{kohde}` ei löytynyt.")
                    
                    paikka = results[0]
                    lat = paikka["latitude"]
                    lon = paikka["longitude"]
                    maa = paikka.get("country", "")

            # 2. HAKU: Haetaan nykyinen sää, sademäärä ja 3 päivän ennuste (Weather API)
            weather_url = "https://api.open-meteo.com/v1/forecast"
            weather_params = {
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,wind_speed_10m,precipitation,weather_code",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min",
                "wind_speed_unit": "ms",
                "timezone": "auto"
            }

            async with session.get(weather_url, params=weather_params) as resp:
                if resp.status != 200:
                    return await interaction.followup.send("❌ Sääpalvelu palautti virheellisen vastauksen.")
                
                w_data = await resp.json()
                current = w_data.get("current", {})
                daily = w_data.get("daily", {})

                temp = current.get("temperature_2m", 0)
                tuntuu = current.get("apparent_temperature", 0)
                tuuli = current.get("wind_speed_10m", 0)
                kosteus = current.get("relative_humidity_2m", 0)
                sade = current.get("precipitation", 0)
                w_code = current.get("weather_code", 0)

                kuvaus, emoji = WMO_KOODIT.get(w_code, ("Tuntematon sääilmiö", "🌡️"))

                vari = 0x00BFFF 
                if temp > 20: 
                    vari = 0xff4500 
                elif temp < 0: 
                    vari = 0xffffff 

                # Käytetään suoraan käyttäjän antamaa syötettä otsikossa
                otsikko_nimi = f"{kohde}"
                if maa and maa.lower() not in kohde.lower():
                    otsikko_nimi += f", {maa}"

                embed = discord.Embed(
                    title=f"{emoji} Sää: {otsikko_nimi}",
                    description=f"**{kuvaus}**",
                    color=vari,
                    timestamp=discord.utils.utcnow()
                )
                
                # Nykyiset säätiedot
                embed.add_field(name="Lämpötila", value=f"**{round(temp, 1)}°C**", inline=True)
                embed.add_field(name="Tuntuu kuin", value=f"{round(tuntuu, 1)}°C", inline=True)
                embed.add_field(name="Sademäärä", value=f"{sade} mm", inline=True)
                embed.add_field(name="Tuuli", value=f"{round(tuuli, 1)} m/s", inline=True)
                embed.add_field(name="Ilmankosteus", value=f"{kosteus}%", inline=True)
                embed.add_field(name="\u200b", value="\u200b", inline=True)                # Tulevien päivien ennuste (3 päivän ennuste)
                ennuste_rivit = []

                if daily and "time" in daily:
                    paivat = daily.get("time", [])
                    max_t = daily.get("temperature_2m_max", [])
                    min_t = daily.get("temperature_2m_min", [])
                    codes = daily.get("weather_code", [])

                    for paiva, paiva_max, paiva_min, paiva_koodi in zip(
                        paivat[:3], max_t[:3], min_t[:3], codes[:3]
                    ):
                        paivan_kuvaus, paivan_emoji = WMO_KOODIT.get(
                            paiva_koodi,
                            ("Tuntematon sääilmiö", "🌡️"),
                        )
                        ennuste_rivit.append(
                            f"**{paiva}:** {paivan_emoji} {paivan_kuvaus}, "
                            f"{round(paiva_min, 1)}–{round(paiva_max, 1)} °C"
                        )

                if ennuste_rivit:
                    embed.add_field(
                        name="Kolmen päivän ennuste",
                        value="\n".join(ennuste_rivit),
                        inline=False,
                    )

            await interaction.followup.send(embed=embed)

        except Exception as exc:
            print(f"Virhe sääkomennossa: {exc}")
            await interaction.followup.send(
                "❌ Sääpalvelussa tapahtui odottamaton virhe."
            )
        finally:
            if ctx_managed and not session.closed:
                await session.close()


async def setup(bot):
    await bot.add_cog(Saa(bot))