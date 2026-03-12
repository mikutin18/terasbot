import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from google import genai

# Ladataan ympäristömuuttujat
load_dotenv()

class TeräsBot(commands.Bot):
    def __init__(self):
        # Intents.all() vaatii, että Discord Developer Portalissa on kaikki asetukset päällä
        intents = discord.Intents.all()
        super().__init__(
            command_prefix="!", 
            intents=intents, 
            help_command=None
        )
        self.db = None
        self.config_col = None
        self.ai = None

    async def setup_hook(self):
        # 1. MongoDB Alustus
        uri = os.getenv("MONGODB_URI")
        if uri:
            try:
                # Käytetään AsyncIOMotorClientia motor-kirjastosta
                client = AsyncIOMotorClient(uri)
                self.db = client["terasbot_db"]
                self.config_col = self.db["config"]
                print("✅ MongoDB yhteys alustettu.")
            except Exception as e:
                print(f"❌ MongoDB virhe: {e}")
        else:
            print("⚠️ MONGODB_URI puuttuu .env tiedostosta!")

        # 2. Google GenAI Alustus
        ai_key = os.getenv("GEMINI_API_KEY")
        if ai_key:
            try:
                self.ai = genai.Client(api_key=ai_key)
                print("✅ Gemini AI alustettu.")
            except Exception as e:
                print(f"❌ AI-virhe: {e}")

        # 3. Moduulien (Cogs) lataus automaattisesti
        if os.path.exists("./cogs"):
            for filename in os.listdir("./cogs"):
                if filename.endswith(".py"):
                    try:
                        await self.load_extension(f"cogs.{filename[:-3]}")
                        print(f"📦 Ladattu moduuli: {filename}")
                    except Exception as e:
                        print(f"⚠️ Virhe moduulissa {filename}: {e}")
        
        # 4. Slash-komentojen synkronointi Discordiin
        try:
            print("🔄 Synkronoidaan slash-komentoja...")
            await self.tree.sync()
            print("✅ Slash-komennot synkronoitu.")
        except Exception as e:
            print(f"❌ Synkronointivirhe: {e}")

    async def on_ready(self):
        print("---")
        print(f"🚀 {self.user} on nyt livenä!")
        print(f"🆔 ID: {self.user.id}")
        print("---")
        
        # RESTART VAHVISTUS - Tässä on korjattu 'is not None' tarkistus
        if self.db is not None:
            try:
                restart_data = await self.db.restart_info.find_one({"_id": "last_restart"})
                if restart_data and restart_data.get("status") == "restarting":
                    channel_id = restart_data.get("channel_id")
                    channel = self.get_channel(channel_id)
                    if channel:
                        embed = discord.Embed(
                            description="✅ **Botti on käynnistynyt onnistuneesti uudelleen!**",
                            color=0x2ecc71
                        )
                        await channel.send(embed=embed)
                    
                    # Nollataan tila tietokantaan
                    await self.db.restart_info.update_one(
                        {"_id": "last_restart"}, 
                        {"$set": {"status": "online"}}
                    )
            except Exception as e:
                print(f"⚠️ Virhe restart-vahvistuksessa: {e}")

        # Asetetaan botin tila
        await self.change_presence(
            activity=discord.CustomActivity(name="🦾 TeräsBot AI | /ohje")
        )

    # Globaali tarkistus kaikille interaktioille (esim. Blacklist)
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # Korjattu MongoDB-tarkistus tässäkin
        if self.db is None:
            return True

        bl_data = await self.db.blacklist.find_one({"user_id": interaction.user.id})
        if bl_data:
            syy = bl_data.get("syy", "Ei määritettyä syytä.")
            await interaction.response.send_message(
                f"🚫 **Pääsy evätty.** Sinut on estetty käyttämästä tätä bottia.\nSyy: `{syy}`", 
                ephemeral=True
            )
            return False
        return True

# Käynnistetään botti
if __name__ == "__main__":
    bot = TeräsBot()
    token = os.getenv("DISCORD_TOKEN")
    
    if token:
        try:
            bot.run(token)
        except Exception as e:
            print(f"❌ Kriittinen virhe käynnistyksessä: {e}")
    else:
        print("❌ Virhe: DISCORD_TOKEN puuttuu .env-tiedostosta!")
