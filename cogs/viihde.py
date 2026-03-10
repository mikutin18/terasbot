import discord
from discord import app_commands
from discord.ext import commands
import os
import random
import aiohttp

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.api_key = os.getenv("GEMINI_API_KEY")

    async def hanki_ai_vastaus(self, prompt):
        """Suora yhteys Googleen ilman oikuttelevia kirjastoja."""
        # Käytetään gemini-1.5-flashia, koska se on vakain suorissa kutsuissa
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
        headers = {'Content-Type': 'application/json'}
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }]
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['candidates'][0]['content']['parts'][0]['text']
                    else:
                        virhe_data = await resp.json()
                        print(f"AI-virhekoodi: {resp.status} - {virhe_data}")
                        return None
        except Exception as e:
            print(f"Yhteysvirhe AI-palvelimeen: {e}")
            return None

    @app_commands.command(name="vitsi", description="🤣 Pyydä TeräsBottia kertomaan vitsi (AI)")
    async def kerro_vitsi(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        ai_tyylit = ["huono puujalkavitsi", "ironinen vitsi", "nörttivitsi", "isivitsi"]
        prompt = f"Kerro yksi lyhyt {random.choice(ai_tyylit)} suomeksi. Vain vitsi, ei muuta tekstiä."
        
        vastaus = await self.hanki_ai_vastaus(prompt)
        
        if vastaus:
            await interaction.followup.send(f"**TeräsBotin huumorinurkka:**\n{vastaus}")
        else:
            # Varavitsi, jos AI on alhaalla
            vitsit = [
                "Mitä eroa on tynnyrillä ja insinöörillä? - Tynnyri voi joskus olla täys.",
                "Miksi tietokone meni lääkäriin? - Sillä oli virus.",
                "Mitä nörtti teki saunassa? - Etsi hotspottia."
            ]
            await interaction.followup.send(f"**Vitsivarasto on jumissa, mutta tässä hätävara:**\n{random.choice(vitsit)}")

    @app_commands.command(name="ennustus", description="🔮 TeräsBot ennustaa tulevaisuutesi (AI)")
    async def ennusta(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        prompt = f"Käyttäjä kysyi: '{kysymys}'. Anna lyhyt, mystinen ja hieman humoristinen ennustus suomeksi."
        vastaus = await self.hanki_ai_vastaus(prompt)
        
        if vastaus:
            embed = discord.Embed(title="🔮 Kristallipallo sanoo...", description=vastaus, color=0x9b59b6)
            embed.set_footer(text=f"Kysymys: {kysymys}")
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("❌ Kristallipallo on tällä hetkellä sumuinen. Yritä myöhemmin uudelleen.")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
