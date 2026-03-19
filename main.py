import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        # Prefix on !, mutta käytämme pääasiassa Slash-komentoja (/)
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        self.db = None
        self.config_col = None
        # PÄIVITETTY: Haetaan Groq-avain Geminin sijaan
        self.ai_key = os.getenv("GROQ_API_KEY") 

    async def setup_hook(self):
        # MongoDB-yhteys
        try:
            self.mongo_client = AsyncIOMotorClient(os.getenv("MONGODB_URI"))
            self.db = self.mongo_client["terasbot_db"]
            self.config_col = self.db["config"]
            print("🗄️ MongoDB yhteys luotu.")
        except Exception as e:
            print(f"❌ MongoDB virhe: {e}")
        
        # Ladataan kaikki Cog-tiedostot cogs-kansiosta
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    print(f"📦 Ladattu: {filename}")
                except Exception as e:
                    print(f"❌ Virhe ladattaessa {filename}: {e}")
        
        # Synkronoidaan Slash-komennot Discordiin
        await self.tree.sync()
        print("✅ Slash-komennot synkronoitu ja botti valmis!")

async def main():
    # Varmistetaan että token löytyy ennen aloitusta
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        print("❌ Virhe: DISCORD_TOKEN puuttuu!")
        return

    bot = TerasBot()
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
