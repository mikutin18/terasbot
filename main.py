import discord
from discord.ext import commands
import motor.motor_asyncio
import os
import asyncio
from dotenv import load_dotenv

# Ladataan ympäristömuuttujat .env tiedostosta
load_dotenv()

# Yritetään tuoda uusi google-genai kirjasto
try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False
    print("⚠️ VAROITUS: 'google-genai' ei ole asennettu. AI-toiminnot eivät toimi.")

class TerasBot(commands.Bot):
    def __init__(self):
        # Määritetään tarvittavat oikeudet
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True # Tarvitaan synttäreihin ja raportteihin
        
        super().__init__(
            command_prefix="!", 
            intents=intents,
            help_command=None
        )
        
        # Alustetaan tietokanta (MongoDB)
        # Käytetään ympäristömuuttujaa, tai oletuksena localhostia
        mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
        self.mongo_client = motor.motor_asyncio.AsyncIOMotorClient(mongo_uri)
        self.db = self.mongo_client["terasbot_db"]
        self.config_col = self.db["config"]
        
        # Alustetaan AI (Google Gemini uusi versio)
        self.ai = None
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key and HAS_GENAI:
            try:
                self.ai = genai.Client(api_key=api_key)
                print("✅ AI: Gemini Client alustettu onnistuneesti.")
            except Exception as e:
                print(f"❌ AI: Virhe alustuksessa: {e}")
        else:
            print("❌ AI: GEMINI_API_KEY puuttuu tai kirjastoa ei löytynyt.")

    async def setup_hook(self):
        """Suoritetaan kerran botin käynnistyessä."""
        print("\n--- Ladataan moduulit ---")
        
        # Varmistetaan että cogs-kansio on olemassa
        if not os.path.exists('./cogs'):
            os.makedirs('./cogs')
            print("📁 Luotu puuttuva 'cogs' kansio.")

        # Ladataan kaikki .py tiedostot cogs-kansiosta
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                try:
                    await self.load_extension(f'cogs.{filename[:-3]}')
                    print(f"✅ Ladattu: {filename}")
                except Exception as e:
                    print(f"❌ Virhe moduulissa {filename}: {e}")
        
        # Synkronoidaan Slash-komennot (voi kestää hetken)
        try:
            print("--- Synkronoidaan Slash-komennot ---")
            synced = await self.tree.sync()
            print(f"✅ Synkronoitu {len(synced)} komentoa.")
        except Exception as e:
            print(f"❌ Slash-synkronointivirhe: {e}")

    async def on_ready(self):
        print(f"\n--- BOTTI LINJOILLA ---")
        print(f"Käyttäjä: {self.user}")
        print(f"ID: {self.user.id}")
        print(f"Kiltoja: {len(self.guilds)}")
        print("------------------------\n")
        
        # Asetetaan alkutila
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching, 
                name="Render Pro | /kysy"
            )
        )

async def main():
    # Tarkistetaan token ennen aloitusta
    token = os.getenv("DISCORD_TOKEN")
    
    if not token or token == "sinun_token_tahan":
        print("❌ VIRHE: DISCORD_TOKEN puuttuu .env-tiedostosta!")
        print("Mene osoitteeseen: https://discord.com/developers/applications")
        return

    bot = TerasBot()
    
    async with bot:
        try:
            await bot.start(token)
        except discord.errors.LoginFailure:
            print("❌ VIRHE: Discord-token on virheellinen (401 Unauthorized).")
            print("Resetoi token Developer Portalissa ja päivitä .env tiedosto.")
        except Exception as e:
            print(f"❌ Odottamaton virhe käynnistyksessä: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Botti sammutettu käyttäjän toimesta.")
