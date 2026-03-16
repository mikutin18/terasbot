import discord
from discord import app_commands
from discord.ext import commands
import asyncio

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message):
        # Älä tarkista botin omia viestejä tai jos AI ei ole päällä
        if message.author.bot or self.bot.ai is None:
            return

        # Tarkistetaan vain viestit, joissa on tekstiä ja jotka ovat tarpeeksi pitkiä
        if len(message.content) < 5:
            return

        # AI-analyysi taustalla
        try:
            prompt = (
                f"Analysoi seuraava viesti. Onko se vihamielinen, erittäin rumaa kieltä tai häirintää? "
                f"Vastaa vain yhdellä sanalla: KYLLÄ tai EI. Viesti: {message.content}"
            )
            
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model=self.bot.ai_malli,
                contents=prompt
            )
            
            tulos = response.text.strip().upper()
            
            if "KYLLÄ" in tulos:
                try:
                    await message.delete()
                    await message.channel.send(
                        f"⚠️ {message.author.mention}, tekoäly luokitteli viestisi sääntöjen vastaiseksi ja se poistettiin.",
                        delete_after=10
                    )
                    print(f"🛡️ AI poisti viestin käyttäjältä {message.author}: {message.content}")
                except discord.Forbidden:
                    print(f"⚠️ Ei oikeuksia poistaa viestiä kanavalla {message.channel}")
        except Exception as e:
            # Hiljainen virheen käsittely, ettei botti spämmää logeja jokaisesta viestistä
            pass

    @app_commands.command(name="siivoa", description="🧹 Poista tietty määrä viestejä")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def siivoa(self, interaction: discord.Interaction, määrä: int):
        if määrä < 1 or määrä > 100:
            return await interaction.response.send_message("Anna luku väliltä 1-100.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=määrä)
        await interaction.followup.send(f"✅ Poistettu {len(deleted)} viestiä.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
