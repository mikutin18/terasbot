import discord
from discord import app_commands
from discord.ext import commands
import random
import datetime
import asyncio

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.varavitsit = [
            "Miksi tietokone meni lääkäriin? Sillä oli virus.",
            "Mitä yhteistä on tietokoneella ja pakastealtaalla? Molemmat menevät jumiin, jos niihin koskee liikaa."
        ]

    @app_commands.command(name="vitsi", description="🤣 Anna tekoälyn kertoa satunnainen vitsi")
    async def vitsi(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = "Kerro lyhyt ja hauska suomenkielinen puujalkavitsi. Vastaa vain vitsillä."
                response = await asyncio.to_thread(
                    self.bot.ai.models.generate_content,
                    model="gemini-1.5-flash",
                    contents=prompt
                )
                await interaction.followup.send(f"🤖 **Tekoäly vitsailee:**\n{response.text.strip()}")
                return
            except Exception as e:
                print(f"❌ AI-vitsi virhe: {e}")
        
        await interaction.followup.send(f"😄 {random.choice(self.varavitsit)}")

    @app_commands.command(name="ennustus", description="🔮 Kysy kristallipallolta AI-ennustus")
    async def ennustus(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()

        embed = discord.Embed(
            title="🔮 Kristallipallon näky",
            color=0x9b59b6,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Kysymys:", value=kysymys, inline=False)

        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = f"Toimi mystisenä kristallipallona. Käyttäjä kysyy: '{kysymys}'. Anna lyhyt, mystinen suomenkielinen ennustus."
                response = await asyncio.to_thread(
                    self.bot.ai.models.generate_content,
                    model="gemini-1.5-flash",
                    contents=prompt
                )
                vastaus = response.text.strip()
            except Exception as e:
                vastaus = "Tähdet ovat sumun peitossa..."
        else:
            vastaus = "Kyllä!"

        embed.add_field(name="Vastaus:", value=f"*{vastaus}*", inline=False)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rakkausmittari", description="💖 Testaa yhteensopivuus")
    async def love(self, interaction: discord.Interaction, kohde: discord.Member):
        prosentti = random.randint(0, 100)
        mittari = "❤️" * (prosentti // 10) + "🖤" * (10 - (prosentti // 10))
        embed = discord.Embed(title="💖 Rakkausmittari", color=0xff1493)
        embed.add_field(name="Tulos", value=f"**{prosentti}%**")
        embed.add_field(name="Mittari", value=mittari, inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa")
    async def noppa(self, interaction: discord.Interaction, sivut: int = 6):
        tulos = random.randint(1, max(2, sivut))
        await interaction.response.send_message(f"🎲 Heitit **D{sivut}**. Tulos: **{tulos}**")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
