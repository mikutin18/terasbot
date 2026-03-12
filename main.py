import discord
from discord import app_commands
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from google import genai # Uusi Google GenAI -kirjasto

# Ladataan ympäristömuuttujat .env-tiedostosta
load_dotenv()

class TeräsBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(
            command_prefix="!", 
            intents=intents,
            help_command=None
        )
        # Alustetaan muuttujat, jotta niihin voidaan viitata moduuleista
        self.db = None
        self.config_col = None
        self.ai = None

    async def setup_hook(self):
        # 1. MongoDB Alustus
        uri = os.getenv("MONGODB_URI")
        if uri:
            try:
                client = AsyncIOMotorClient(uri)
                self.db = client["terasbot_db"]
                self.config_col = self.db["config"]
                print("✅ MongoDB yhteys alustettu.")
            except Exception as e:
                print(f"❌ MongoDB virhe: {e}")

        # 2. Google GenAI Alustus
        ai_key = os.getenv("GEMINI_API_KEY")
        if ai_key:
            try:
                self.ai = genai.Client(api_key=ai_key)
                print("✅ Gemini AI alustettu.")
            except Exception as e:
                print(f"❌ AI-virhe: {e}")

        # 3. Moduulien lataus
        if os.path.exists("./cogs"):
            for filename in os.listdir("./cogs"):
                if filename.endswith(".py"):
                    try:
                        await self.load_extension(f"cogs.{filename[:-3]}")
                        print(f"📦 Ladattu: {filename}")
                    except Exception as e:
                        print(f"⚠️ Virhe moduulissa {filename}: {e}")
        
        # 4. Slash-komentojen synkronointi (TÄRKEÄ!)
        # Tämä päivittää /komunnot Discordiin käynnistyksen yhteydessä
        try:
            print("🔄 Synkronoidaan slash-komentoja...")
            synced = await self.tree.sync()
            print(f"✅ Synkronoitu {len(synced)} komentoa.")
        except Exception as e:
            print(f"❌ Synkronointivirhe: {e}")

    async def on_ready(self):
        print("---")
        print(f"🚀 {self.user} on nyt online!")
        print(f"🆔 ID: {self.user.id}")
        print(f"📊 Palvelimia: {len(self.guilds)}")
        print("---")
        
        await self.change_presence(
            activity=discord.CustomActivity(name="🦾 TeräsBot AI | /apu")
        )

    # Globaali interaction check (esim. blacklistille)
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.db is None:
            return True

        # Blacklist-tarkistus
        bl_data = await self.db.blacklist.find_one({"user_id": interaction.user.id})
        if bl_data:
            syy = bl_data.get("syy", "Ei määritettyä syytä.")
            await interaction.response.send_message(
                f"🚫 **Pääsy evätty.** Sinut on estetty käyttämästä bottia.\nSyy: `{syy}`", 
                ephemeral=True
            )
            return False
        return True

# Käynnistys
if __name__ == "__main__":
    bot = TeräsBot()
    token = os.getenv("DISCORD_TOKEN")
    
    if not token:
        print("❌ ERROR: DISCORD_TOKEN puuttuu .env-tiedostosta!")
    else:
        try:
            bot.run(token)
        except discord.LoginFailure:
            print("❌ ERROR: Virheellinen Discord Token!")
        except Exception as e:
            print(f"❌ ERROR käynnistyksessä: {e}")
