import discord
from discord import app_commands
from discord.ext import commands
import asyncio

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä mitä tahansa")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        if not hasattr(self.bot, 'ai') or self.bot.ai is None:
            return await interaction.followup.send("❌ AI ei ole alustettu oikein. Tarkista lokit.")

        try:
            # Suoritetaan AI-haku omassa säikeessään, jotta botti ei hyydy
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, 
                lambda: self.bot.ai.generate_content(kysymys)
            )
            
            vastauksen_teksti = response.text
            
            # Discord-viestin maksimipituus on 2000 merkkiä
            if len(vastauksen_teksti) > 1950:
                vastauksen_teksti = vastauksen_teksti[:1950] + "..."

            embed = discord.Embed(
                title="🤖 TeräsBot AI vastaa", 
                description=vastauksen_teksti, 
                color=0x3498db
            )
            embed.set_footer(text=f"Kysyjä: {interaction.user.name} | Malli: Gemini 1.5 Flash")
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            print(f"❌ AI Virhe: {e}")
            await interaction.followup.send(f"❌ Virhe tekoälyvastauksessa: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
