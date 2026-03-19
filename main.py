import discord
from discord.ext import commands
import motor.motor_asyncio
import os
import asyncio

class TerasBot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix="!",
            intents=discord.Intents.all()
        )
        self.db = None
        self.config_col = None

    async def setup_hook(self):
        # 🗄️ TIETOKANTAYHTEYS
        uri = os.getenv("MONGODB_URL")
        
        if uri:
            try:
                # Alustetaan client
                self.db_client = motor.motor_asyncio.AsyncIOMotorClient(uri)
                
                # HAETAAN TIETOKANTA:
                # Jos URL:n lopussa on nimi (esim. /nimi), käytetään sitä.
                # Jos ei ole, pakotetaan nimeksi 'terasbot_db'.
                try:
                    self.db = self.db_client.get_default_database()
                except:
                    self.db = None

                if self.db is None:
                    self.db = self.db_client["terasbot_db"]
                
                self.config_col = self.db["config"]
                print(f"🗄️ MongoDB yhteys luotu: {self.db.name}")
            except Exception as e:
                print(f"❌ Kriittinen virhe tietokantayhteydessä: {e}")
        else:
            print("⚠️ VAROITUS: MONGODB_URL-muuttujaa ei löytynyt!")

        # 📦 LADATAAN COGIT
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                try:
                    await self.load_extension(f'cogs.{filename[:-3]}')
                    print(f"📦 Ladattu: {filename}")
                except Exception as e:
                    print(f"❌ Virhe ladattaessa {filename}: {e}")

        # 🔄 SYNKRONOINTI
        await self.tree.sync()
        print("✅ Slash-komennot synkronoitu!")

bot = TerasBot()

async def main():
    async with bot:
        token = os.getenv("DISCORD_TOKEN")
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
