import discord
from discord.ext import commands
from google import genai
from google.genai import types
import os
import logging

logger = logging.getLogger('terasbot')
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

BOTIN_LUONNE = """Olet TeräsBot, Teräsmies-striimaajan uskollinen, mutta hieman sarkastinen ja hauska Discord-botti.
Tykkäät videopeleistä, energiajuomista ja kuittailet rennosti käyttäjille. 
Käytät paljon emojeita ja puhut aina suomea. Vastaat ytimekkäästi ja hauskasti Discord-chatin tyyliin, älä kirjoita liian pitkiä esseitä."""

class Tekoaly(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        if self.bot.user.mentioned_in(message):
            if not self.client:
                return await message.reply("❌ Tekoälyn aivot puuttuvat! (GEMINI_API_KEY puuttuu Railwaysta)")

            puhdas_viesti = message.content.replace(f'<@{self.bot.user.id}>', '').strip()
            if not puhdas_viesti:
                return await message.reply("Mitäs asiaa? Kysy jotain, niin vastaan! 🤖")

            async with message.channel.typing():
                try:
                    response = await self.client.aio.models.generate_content(
                        model='gemini-2.0-flash',
                        contents=puhdas_viesti,
                        config=types.GenerateContentConfig(system_instruction=BOTIN_LUONNE)
                    )
                    vastaus = response.text[:1996] + "..." if len(response.text) > 2000 else response.text
                    await message.reply(vastaus)
                except Exception as e:
                    logger.error(f"Virhe tekoälyssä: {e}")
                    await message.reply("Nyt meni virtapiirit oikoseen, yritä kohta uudelleen! ⚡")

async def setup(bot):
    await bot.add_cog(Tekoaly(bot))
