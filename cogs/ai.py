import discord
from discord import app_commands
from discord.ext import commands
import google.generativeai as genai
import os
from datetime import datetime
import re

class AI(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Haetaan API-avain Railwayn muuttujista
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
        else:
            self.model = None

    # 🤖 AI-VASTAUS (Kun botti mainitaan viestissä)
    @commands.Cog.listener()
    async def on_message(self, message):
        # Ohitetaan botit ja komennot
        if message.author.bot or message.content.startswith('/'):
            return

        # Jos bottia tägätään ja AI-malli on ladattu
        if self.bot.user.mentioned_in(message) and self.model:
            # Puhdistetaan @TeräsBot tägi tekstistä
            kysymys = re.sub(f'<@!?{self.bot.user.id}>', '', message.content).strip()
            
            if not kysymys:
                await message.reply("Moro! Kysy multa jotain, niin käytän Gemini-älyäni vastaamiseen! 🤖")
                return

            async with message.channel.typing():
                try:
                    # Persoonallisuusohje AI:lle
                    ohje = (
                        "Olet TeräsBot, rento mutta asiallinen suomalainen AI-apulainen Discordissa. "
                        "Vastaat lyhyesti ja ytimekkäästi, ellet pyydä muuta. "
                        f"Käyttäjä {message.author.display_name} sanoo: {kysymys}"
                    )
                    response = self.model.generate_content(ohje)
                    await message.reply(message.author.mention + " " + response.text[:1900])
                except Exception as e:
                    await message.reply(f"❌ Jotain meni pieleen tekoälyn kanssa: {e}")

    # 📝 VIESTIEN TIIVISTYS (Slash-komento)
    @app_commands.command(name="tiivistä", description="🤖 Tee yhteenveto kanavan viimeisimmistä keskusteluista")
    async def summarize(self, interaction: discord.Interaction, viestimäärä: int = 50):
        if not self.model:
            return await interaction.response.send_message("❌ AI-ominaisuus ei ole käytössä (API-avain puuttuu Railwaysta).", ephemeral=True)
        
        # Rajoitetaan määrä järkeväksi
        if viestimäärä > 100: viestimäärä = 100

        await interaction.response.defer()

        # Kerätään viestihistoria
        historia = []
        async for msg in interaction.channel.history(limit=viestimäärä):
            if not msg.author.bot and msg.content:
                historia.append(f"{msg.author.display_name}: {msg.content}")

        if not historia:
            return await interaction.followup.send("❌ En löytänyt tarpeeksi viestejä tiivistettäväksi.")

        # Käännetään lista, jotta se on aikajärjestyksessä
        tekstimassa = "\n".join(reversed(historia))
        
        prompt = (
            "Tiivistä seuraava Discord-keskustelu napakaksi ja helposti luettavaksi suomeksi. "
            "Kerro mitä on tapahtunut ja ketkä ovat olleet aktiivisimpia. "
            "Käytä huumoria jos sopii.\n\n"
            f"KESKUSTELU:\n{tekstimassa}"
        )

        try:
            vastaus = self.model.generate_content(prompt)
            
            embed = discord.Embed(
                title="🤖 AI-Tilannekatsaus",
                description=vastaus.text,
                color=0x9b59b6,
                timestamp=datetime.utcnow()
            )
            embed.set_footer(text=f"Analysoitu {len(historia)} viestiä")
            await interaction.followup.send(embed=embed)
        except Exception as e:
            await interaction.followup.send(f"❌ Tiivistys epäonnistui: {e}")

async def setup(bot):
    await bot.add_cog(AI(bot))