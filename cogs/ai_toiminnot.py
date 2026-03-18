import discord
from discord import app_commands
from discord.ext import commands

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysy", description="🤖 Kysy tekoälyltä mitä tahansa")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        if not self.bot.ai:
            return await interaction.followup.send("❌ AI ei ole käytössä juuri nyt.")

        try:
            # PAKOTETAAN mallin nimi puhtaaksi tässäkin
            malli_nimi = self.bot.ai_malli.split("/")[-1]

            res = self.bot.ai.models.generate_content(
                model=malli_nimi,
                contents=kysymys
            )
            
            vastauksen_teksti = res.text
            if len(vastauksen_teksti) > 2000:
                vastauksen_teksti = vastauksen_teksti[:1990] + "..."

            embed = discord.Embed(
                title="🤖 TeräsBot AI vastaa", 
                description=vastauksen_teksti, 
                color=0x3498db
            )
            embed.set_footer(text=f"Käytetty malli: {malli_nimi}")
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            print(f"AI-virhe: {e}")
            await interaction.followup.send(f"❌ Virhe tekoälyvastauksessa: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
