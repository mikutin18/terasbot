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
            return await interaction.followup.send("❌ AI ei ole alustettu. Tarkista botin lokit.")

        try:
            # Käytetään kirjaston asynkronista metodia suoraan
            # Tämä ohittaa monet reititysongelmat
            response = await self.bot.ai.generate_content_async(kysymys)
            
            # Varmistetaan että vastaus sisältää tekstiä
            if not response.text:
                return await interaction.followup.send("⚠️ Tekoäly ei osannut vastata tähän.")

            vastauksen_teksti = response.text
            if len(vastauksen_teksti) > 1950:
                vastauksen_teksti = vastauksen_teksti[:1950] + "..."

            embed = discord.Embed(
                title="🤖 TeräsBot AI vastaa", 
                description=vastauksen_teksti, 
                color=0x3498db
            )
            embed.set_footer(text=f"Kysyjä: {interaction.user.name}")
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            print(f"❌ AI Virhe: {e}")
            # Jos virhe on yhä 404, kokeillaan antaa käyttäjälle selkeämpi viesti
            await interaction.followup.send(f"❌ Virhe tekoälyvastauksessa: {str(e)[:100]}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
