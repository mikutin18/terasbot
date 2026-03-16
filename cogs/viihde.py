import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio

class Viihde(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vitsi", description="🤣 Pyydä tekoälyä kertomaan vitsi")
    async def vitsi(self, interaction: discord.Interaction):
        await interaction.response.defer()
        if self.bot.ai is None:
            return await interaction.followup.send("🤖 Vitsit on peruttu (AI ei vastaa).")

        try:
            # Lisätty timeout
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    self.bot.ai.models.generate_content,
                    model=self.bot.ai_malli,
                    contents="Kerro yksi lyhyt ja hauska suomenkielinen vitsi. Älä selitä sitä."
                ), timeout=15.0)
            
            await interaction.followup.send(f"🤣 **Vitsi:**\n{response.text.strip()}")
        except asyncio.TimeoutError:
            await interaction.followup.send("⚠️ Vitsin kertominen kesti liian kauan. Yritä uudelleen!")
        except Exception as e:
            await interaction.followup.send(f"⚠️ Vitsi-generaattori petti: {e}")

    @app_commands.command(name="ennustus", description="🔮 Anna tekoälyn ennustaa tulevaisuutesi")
    async def ennustus(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        if self.bot.ai is None:
            return await interaction.followup.send("🔮 Pallo on sumea juuri nyt.")

        try:
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    self.bot.ai.models.generate_content,
                    model=self.bot.ai_malli,
                    contents=f"Toimi mystisenä ennustajana. Vastaa lyhyesti ja arvoituksellisesti tähän: {kysymys}"
                ), timeout=15.0)
            
            await interaction.followup.send(f"🔮 **Ennustus:**\n{response.text.strip()[:2000]}")
        except asyncio.TimeoutError:
            await interaction.followup.send("⚠️ Ennustuksen saaminen kesti liian kauan.")
        except Exception as e:
            await interaction.followup.send(f"⚠️ Ennustus epäonnistui: {e}")

    @app_commands.command(name="noppa", description="🎲 Heitä noppaa")
    async def noppa(self, interaction: discord.Interaction):
        tulos = random.randint(1, 6)
        # Nopassa ei tarvita deferiä, koska se on välitön
        await interaction.response.send_message(f"🎲 Nopan silmäluvuksi tuli: **{tulos}**")

async def setup(bot):
    await bot.add_cog(Viihde(bot))
