import discord
from discord.ext import commands
import motor.motor_asyncio
import os
import asyncio

class TerasBot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix="!",
            intents=discord.Intents.all(),
            application_id=int(os.getenv("APPLICATION_ID"))
        )
        self.db = None
        self.config_col = None

    async def setup_hook(self):
        # 🗄️ TIETOKANTAYHTEYS
        # Railway käyttää nimeä MONGODB_URL, mutta varmuuden vuoksi katsotaan molemmat
        uri = os.getenv("MONGODB_URL") or os.getenv("MONGO_URI")
        
        if uri:
            try:
                self.db_client = motor.motor_asyncio.AsyncIOMotorClient(uri)
                # Hae oletustietokunta Railwaysta
                self.db = self.db_client.get_default_database()
                self.config_col = self.db["config"]
                print("🗄️ MongoDB yhteys luotu onnistuneesti pilveen.")
            except Exception as e:
                print(f"❌ Virhe tietokantayhteydessä: {e}")
        else:
            print("⚠️ VAROITUS: MONGODB_URL ympäristömuuttujaa ei löytynyt!")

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
bot.run(os.getenv("DISCORD_TOKEN"))
