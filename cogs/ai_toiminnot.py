import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return await interaction.followup.send("❌ API-avain puuttuu!")

        # Kokeillaan täysin puhdasta v1-polkua ilman ylimääräisiä etuliitteitä
        # Huom: gemini-1.5-flash ilman -latest päätettä on usein varmempi v1-rajapinnassa
        api_url = "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent"

        payload = {
            "contents": [{
                "parts": [{"text": kysymys}]
            }]
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(f"{api_url}?key={api_key}", json=payload) as resp:
                    data = await resp.json()
                    
                    if resp.status == 200:
                        vastaus = data['candidates'][0]['content']['parts'][0]['text']
                        embed = discord.Embed(
                            title="🤖 TeräsBot AI",
                            description=vastaus[:1950],
                            color=0x3498db
                        )
                        await interaction.followup.send(embed=embed)
                    else:
                        # Jos tämäkään ei toimi, kokeillaan "gemini-pro" -mallia heti perään samassa funktiossa
                        error_msg = data.get('error', {}).get('message', 'Tuntematon virhe')
                        
                        # Automaattinen vaihto Gemini Prohon jos 404
                        pro_url = "https://generativelanguage.googleapis.com/v1/models/gemini-pro:generateContent"
                        async with session.post(f"{pro_url}?key={api_key}", json=payload) as pro_resp:
                            pro_data = await pro_resp.json()
                            if pro_resp.status == 200:
                                vastaus = pro_data['candidates'][0]['content']['parts'][0]['text']
                                return await interaction.followup.send(f"🤖 **(Gemini Pro):** {vastaus[:1900]}")
                            else:
                                await interaction.followup.send(f"❌ API-virhe: {error_msg} (Koodi: {resp.status})")

        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
