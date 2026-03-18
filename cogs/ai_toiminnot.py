import discord
from discord import app_commands
from discord.ext import commands

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        # Varmistetaan, että malli on alustettu main.py:ssä (self.bot.ai = genai.GenerativeModel(...))
        if not hasattr(self.bot, 'ai') or self.bot.ai is None:
            return await interaction.followup.send("❌ AI-moottoria ei ole alustettu. Tarkista botin käynnistysloki.")

        try:
            # Käytetään asynkronista metodia, joka kuuluu google-generativeai -kirjastoon
            response = await self.bot.ai.generate_content_async(kysymys)
            
            vastaus = response.text
            if len(vastaus) > 2000:
                vastaus = vastaus[:1990] + "..."

            embed = discord.Embed(
                title="🤖 TeräsBot AI", 
                description=vastaus, 
                color=0x3498db
            )
            embed.set_footer(text=f"Malli: Gemini 1.5 Flash | Käyttäjä: {interaction.user.name}")
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            print(f"❌ AI Virhe: {e}")
            await interaction.followup.send(f"❌ Virhe: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
