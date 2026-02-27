import discord
from discord.ext import commands
from google import genai
from google.genai import types
import os
import logging

logger = logging.getLogger('terasbot')

# Haetaan API-avain Railwayn ympäristömuuttujista
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# ==========================================
# 🧠 MÄÄRITÄ BOTIN LUONNE TÄHÄN!
# ==========================================
BOTIN_LUONNE = """Olet TeräsBot, Teräsmies-striimaajan uskollinen, mutta hieman sarkastinen ja hauska Discord-botti.
Tykkäät videopeleistä, energiajuomista ja kuittailet rennosti käyttäjille. 
Käytät paljon emojeita ja puhut aina suomea. Vastaat ytimekkäästi ja hauskasti Discord-chatin tyyliin, älä kirjoita liian pitkiä esseitä."""

class Tekoaly(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Alustetaan uusin Google GenAI asynkronisesti
        if GEMINI_API_KEY:
            self.client = genai.Client(api_key=GEMINI_API_KEY)
        else:
            self.client = None

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # Botti ei saa vastata itselleen tai muille boteille
        if message.author.bot:
            return

        # Tarkistetaan, tägättiinkö botin nimi viestissä (esim. @TeräsBot)
        if self.bot.user.mentioned_in(message):
            if not self.client:
                return await message.reply("❌ Tekoälyn aivot puuttuvat! (GEMINI_API_KEY puuttuu Railwaysta)")

            # Poistetaan itse tägäys tekstistä, jotta tekoäly ymmärtää vain itse kysymyksen
            puhdas_viesti = message.content.replace(f'<@{self.bot.user.id}>', '').strip()
            
            if not puhdas_viesti:
                return await message.reply("Mitäs asiaa? Kysy jotain, niin vastaan! 🤖")

            # Laitetaan Discordiin näkyviin "TeräsBot kirjoittaa..."
            async with message.channel.typing():
                try:
                    # Kysytään vastaus varmalta ja nopealta 1.5-flash mallilta
                    response = await self.client.aio.models.generate_content(
                        model='gemini-1.5-flash',
                        contents=puhdas_viesti,
                        config=types.GenerateContentConfig(
                            system_instruction=BOTIN_LUONNE
                        )
                    )
                    vastaus = response.text

                    # Discordin viestimaksimi on 2000 merkkiä
                    if len(vastaus) > 2000:
                        vastaus = vastaus[:1996] + "..."

                    # Vastataan käyttäjälle!
                    await message.reply(vastaus)
                except Exception as e:
                    logger.error(f"Virhe tekoälyssä: {e}")
                    await message.reply("Nyt meni virtapiirit oikoseen, yritä kohta uudelleen! ⚡")

async def setup(bot):
    await bot.add_cog(Tekoaly(bot))import discord
from discord.ext import commands
from google import genai
from google.genai import types
import os
import logging

logger = logging.getLogger('terasbot')

# Haetaan API-avain Railwayn ympäristömuuttujista
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# ==========================================
# 🧠 MÄÄRITÄ BOTIN LUONNE TÄHÄN!
# ==========================================
BOTIN_LUONNE = """Olet TeräsBot, Teräsmies-striimaajan uskollinen, mutta hieman sarkastinen ja hauska Discord-botti.
Tykkäät videopeleistä, energiajuomista ja kuittailet rennosti käyttäjille. 
Käytät paljon emojeita ja puhut aina suomea. Vastaat ytimekkäästi ja hauskasti Discord-chatin tyyliin, älä kirjoita liian pitkiä esseitä."""

class Tekoaly(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Alustetaan uusin Google GenAI asynkronisesti
        if GEMINI_API_KEY:
            self.client = genai.Client(api_key=GEMINI_API_KEY)
        else:
            self.client = None

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # Botti ei saa vastata itselleen tai muille boteille
        if message.author.bot:
            return

        # Tarkistetaan, tägättiinkö botin nimi viestissä (esim. @TeräsBot)
        if self.bot.user.mentioned_in(message):
            if not self.client:
                return await message.reply("❌ Tekoälyn aivot puuttuvat! (GEMINI_API_KEY puuttuu Railwaysta)")

            # Poistetaan itse tägäys tekstistä, jotta tekoäly ymmärtää vain itse kysymyksen
            puhdas_viesti = message.content.replace(f'<@{self.bot.user.id}>', '').strip()
            
            if not puhdas_viesti:
                return await message.reply("Mitäs asiaa? Kysy jotain, niin vastaan! 🤖")

            # Laitetaan Discordiin näkyviin "TeräsBot kirjoittaa..."
            async with message.channel.typing():
                try:
                    # Kysytään vastaus varmalta ja nopealta 1.5-flash mallilta
                    response = await self.client.aio.models.generate_content(
                        model='gemini-1.5-flash',
                        contents=puhdas_viesti,
                        config=types.GenerateContentConfig(
                            system_instruction=BOTIN_LUONNE
                        )
                    )
                    vastaus = response.text

                    # Discordin viestimaksimi on 2000 merkkiä
                    if len(vastaus) > 2000:
                        vastaus = vastaus[:1996] + "..."

                    # Vastataan käyttäjälle!
                    await message.reply(vastaus)
                except Exception as e:
                    logger.error(f"Virhe tekoälyssä: {e}")
                    await message.reply("Nyt meni virtapiirit oikoseen, yritä kohta uudelleen! ⚡")

async def setup(bot):
    await bot.add_cog(Tekoaly(bot))import discord
from discord.ext import commands
from google import genai
from google.genai import types
import os
import logging

logger = logging.getLogger('terasbot')

# Haetaan API-avain Railwayn ympäristömuuttujista
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# ==========================================
# 🧠 MÄÄRITÄ BOTIN LUONNE TÄHÄN!
# ==========================================
BOTIN_LUONNE = """Olet TeräsBot, Teräsmies-striimaajan uskollinen, mutta hieman sarkastinen ja hauska Discord-botti.
Tykkäät videopeleistä, energiajuomista ja kuittailet rennosti käyttäjille. 
Käytät paljon emojeita ja puhut aina suomea. Vastaat ytimekkäästi ja hauskasti Discord-chatin tyyliin, älä kirjoita liian pitkiä esseitä."""

class Tekoaly(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Alustetaan uusin Google GenAI asynkronisesti (.aio), jottei koko botti jumiudu vastausta miettiessä
        if GEMINI_API_KEY:
            self.client = genai.Client(api_key=GEMINI_API_KEY).aio
        else:
            self.client = None

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # Botti ei saa vastata itselleen tai muille boteille
        if message.author.bot:
            return

        # Tarkistetaan, tägättiinkö botin nimi viestissä (esim. @TeräsBot)
        if self.bot.user.mentioned_in(message):
            if not self.client:
                return await message.reply("❌ Tekoälyn aivot puuttuvat! (GEMINI_API_KEY puuttuu Railwaysta)")

            # Poistetaan itse tägäys tekstistä, jotta tekoäly ymmärtää vain itse kysymyksen
            puhdas_viesti = message.content.replace(f'<@{self.bot.user.id}>', '').strip()
            
            if not puhdas_viesti:
                return await message.reply("Mitäs asiaa? Kysy jotain, niin vastaan! 🤖")

            # Laitetaan Discordiin näkyviin "TeräsBot kirjoittaa..."
            async with message.channel.typing():
                try:
                    # Kysytään vastaus uusimmalta Gemini-mallilta
                    response = await self.client.models.generate_content(
                        model='gemini-2.5-flash',
                        contents=puhdas_viesti,
                        config=types.GenerateContentConfig(
                            system_instruction=BOTIN_LUONNE
                        )
                    )
                    vastaus = response.text

                    # Discordin viestimaksimi on 2000 merkkiä
                    if len(vastaus) > 2000:
                        vastaus = vastaus[:1996] + "..."

                    # Vastataan käyttäjälle!
                    await message.reply(vastaus)
                except Exception as e:
                    logger.error(f"Virhe tekoälyssä: {e}")
                    await message.reply("Nyt meni virtapiirit oikoseen, yritä kohta uudelleen! ⚡")

async def setup(bot):
    await bot.add_cog(Tekoaly(bot))


