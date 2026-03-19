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

    async def setup_hook(self):
        # 🗄️ TIETOKANTAYHTEYS (Railwayn MONGODB_URL)
        uri = os.getenv("MONGODB_URL") or os.getenv("MONGO_URI")
        
        if uri:
            try:
                # Alustetaan client
                self.db_client = motor.motor_asyncio.AsyncIOMotorClient(
                    uri, 
                    serverSelectionTimeoutMS=5000
                )
                # Valitaan tietokanta (get_default_database hakee sen URL-osoitteesta)
                self.db = self.db_client.get_default_database()
                
                # Testataan yhteys heti
                await self.db_client.admin.command('ping')
                print("🗄️ MongoDB yhteys luotu onnistuneesti pilveen.")
            except Exception as e:
                print(f"❌ Kriittinen virhe tietokantayhteydessä: {e}")
        else:
            print("⚠️ VAROITUS: Tietokantamuuttujaa (MONGODB_URL) ei löytynyt!")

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

# Botin käynnistys
bot = TerasBot()

async def main():
    async with bot:
        await bot.start(os.getenv("DISCORD_TOKEN"))

if __name__ == "__main__":
    asyncio.run(main())
