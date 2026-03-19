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
        self.db_client = None
        self.config_col = None

    async def setup_hook(self):
        # 🗄️ TIETOKANTAYHTEYS
        uri = os.getenv("MONGODB_URL") or os.getenv("MONGO_URI")
        
        if uri:
            try:
                self.db_client = motor.motor_asyncio.AsyncIOMotorClient(
                    uri, 
                    serverSelectionTimeoutMS=5000
                )
                
                # Pakotetaan tietokannan nimi, jos URL ei sitä sisällä
                # Voit muuttaa 'terasbot_db' nimeksi miksi haluat
                self.db = self.db_client.get_default_database()
                if self.db is None:
                    self.db = self.db_client["terasbot_db"]
                
                self.config_col = self.db["config"]
                
                # Testataan yhteys
                await self.db_client.admin.command('ping')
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

# Botin alustus
bot = TerasBot()

async def main():
    async with bot:
        token = os.getenv("DISCORD_TOKEN")
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
