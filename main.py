import discord
from discord.ext import commands
import motor.motor_asyncio
import os
import asyncio
from dotenv import load_dotenv
import google.generativeai as genai

# ladataan ympäristömuuttujat .env tiedostosta
load_dotenv()

class TeräsBot(commands.Bot):
    def __init__(self):
        # Määritetään tarvittavat oikeudet (Intents)
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True # Tarvitaan synttäreihin ja raportteihin
        
        super().__init__(
            command_prefix="!", 
            intents=intents,
            help_command=None
        )
        
        # Alustetaan tietokanta (MongoDB)
        self.mongo_client = motor.motor_asyncio.AsyncIOMotorClient(os.getenv("MONGO_URI"))
        self.db = self.mongo_client["terasbot_db"]
        self.config_col = self.db["config"] # Palvelinkohtaiset asetukset
        
        # Alustetaan AI (Google Gemini)
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        self.ai = genai
        self.ai_malli = "gemini-pro" # Tai "gemini-1.5-flash"

    async def setup_hook(self):
        """Suoritetaan kerran kun botti käynnistyy."""
        print("--- Ladataan moduulit ---")
        
        # Ladataan kaikki moduulit cogs-kansiosta
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                try:
                    await self.load_extension(f'cogs.{filename[:-3]}')
                    print(f"✅ Ladattu: {filename}")
                except Exception as e:
                    print(f"❌ Virhe ladattaessa {filename}: {e}")
        
        # Synkronoidaan Slash-komennot Discordin kanssa
        # Huom: Globaali synkronointi voi kestää hetken
        await self.tree.sync()
        print("--- Slash-komennot synkronoitu ---")

    async def on_ready(self):
        print(f"--- Botti on linjoilla! ---")
        print(f"Käyttäjä: {self.user}")
        print(f"ID: {self.user.id}")
        
        # Asetetaan oletustila
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching, 
                name="Render Pro | /kysy"
            )
        )

# Käynnistetään botti
async def main():
    bot = TeräsBot()
    async with bot:
        await bot.start(os.getenv("DISCORD_TOKEN"))

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Botti sammutettu manuaalisesti.")
