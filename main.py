import discord
from discord.ext import commands
import os
import asyncio
import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from google import genai

# Ladataan ympäristömuuttujat
load_dotenv()

class TeräsBot(commands.Bot):
    def __init__(self):
        # Intents.all() on välttämätön kaikille toiminnoille
        intents = discord.Intents.all()
        super().__init__(
            command_prefix="!", 
            intents=intents, 
            help_command=None
        )
        self.db = None
        self.config_col = None
        self.ai = None
        # Lisätään start_time uptimen seurantaa varten
        self.start_time = datetime.datetime.now()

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

        # 2. Gemini AI Alustus (KORJATTU v1-versiolla)
        ai_key = os.getenv("GEMINI_API_KEY")
        if ai_key:
            try:
                self.ai = genai.Client(
                    api_key=ai_key,
                    http_options={'api_version': 'v1'}
                )
                print("✅ Gemini AI alustettu (v1).")
            except Exception as e:
                print(f"❌ AI-virhe: {e}")

        # 3. Moduulien (Cogs) lataus
        if os.path.exists("./cogs"):
            for filename in os.listdir("./cogs"):
                if filename.endswith(".py"):
                    try:
                        await self.load_extension(f"cogs.{filename[:-3]}")
                        print(f"📦 Ladattu: {filename}")
                    except Exception as e:
                        print(f"⚠️ Virhe moduulissa {filename}: {e}")
        
        # 4. Synkronointi
        try:
            await self.tree.sync()
            print("✅ Slash-komennot synkronoitu.")
        except Exception as e:
            print(f"❌ Synkronointivirhe: {e}")

    async def on_ready(self):
        print("---")
        print(f"🚀 {self.user} on nyt livenä!")
        print(f"⏰ Käynnistyi: {self.start_time.strftime('%H:%M:%S')}")
        print("---")
        
        # Odotetaan, että botti on täysin valmis
        await self.wait_until_ready()
        
        # Asetetaan tila
        await self.change_presence(activity=discord.CustomActivity(name="🦾 /ohje"))

        # Suoritetaan Hype-generointi käynnistyksen yhteydessä
        await self.generoi_hype()

    async def generoi_hype(self):
        """Luo käynnistysviestin tekoälyllä ilman 404-virhettä."""
        if not self.ai:
            return

        try:
            # Käytetään asyncio.to_thread, jotta bot ei jäädy odotellessa
            response = await asyncio.to_thread(
                self.ai.models.generate_content,
                model="gemini-1.5-flash",
                contents="Kirjoita lyhyt, suomenkielinen ja energinen 'Hype'-tervehdys botin käynnistymisen kunniaksi!"
            )
            print(f"✨ Hype-viesti: {response.text}")
        except Exception as e:
            print(f"❌ Hype-generointi epäonnistui: {e}")

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # Blacklist-tarkistus
        if self.db is not None:
            bl_data = await self.db.blacklist.find_one({"user_id": interaction.user.id})
            if bl_data:
                await interaction.response.send_message("🚫 Olet estetty käyttämästä tätä bottia.", ephemeral=True)
                return False
        return True

if __name__ == "__main__":
    bot = TeräsBot()
    bot.run(os.getenv("DISCORD_TOKEN"))
