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
                self.db_client = motor.motor_asyncio.AsyncIOMotorClient(uri)
                
                # Pakotetaan tietokannan nimi, jos se puuttuu URL:sta. 
                # Tämä korjaa "No default database name" -virheen.
                self.db = self.db_client.get_default_database()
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
        await bot.start(os.getenv("DISCORD_TOKEN"))

if __name__ == "__main__":
    asyncio.run(main())
