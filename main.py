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
        # 🗄️ TIETOKANTAYHTEYS
        uri = os.getenv("MONGODB_URL")
        
        if uri:
            try:
                # Alustetaan client
                self.db_client = motor.motor_asyncio.AsyncIOMotorClient(uri)
                
                # HAETAAN TIETOKANTA:
                # Yritetään hakea URL:n mukainen kanta, muuten käytetään 'terasbot_db'
                try:
                    self.db = self.db_client.get_default_database()
                except:
                    self.db = None

                if self.db is None:
                    self.db = self.db_client["terasbot_db"]
                
                print(f"🗄️ MongoDB yhteys luotu: {self.db.name}")
            except Exception as e:
                print(f"❌ Kriittinen virhe tietokantayhteydessä: {e}")
        else:
            print("⚠️ VAROITUS: MONGODB_URL-muuttujaa ei löytynyt!")

        # 📦 LADATAAN COGIT
        # Varmistetaan että cogs-kansio on olemassa
        if os.path.exists('./cogs'):
            for filename in os.listdir('./cogs'):
                if filename.endswith('.py') and not filename.startswith('__'):
                    try:
                        await self.load_extension(f'cogs.{filename[:-3]}')
                        print(f"📦 Ladattu: {filename}")
                    except Exception as e:
                        print(f"❌ Virhe ladattaessa {filename}: {e}")
        else:
            print("⚠️ VAROITUS: 'cogs'-kansiota ei löytynyt!")

        # 🔄 SLASH-KOMENTOJEN SYNKRONOINTI
        # Tämä varmistaa että /setup ja /backup_nyt näkyvät Discordissa
        try:
            synced = await self.tree.sync()
            print(f"✅ Synkronoitu {len(synced)} slash-komentoa!")
        except Exception as e:
            print(f"❌ Virhe synkronoinnissa: {e}")

    async def on_ready(self):
        print(f"🚀 Kirjauduttu sisään: {self.user.name} ({self.user.id})")
        print("--- TeräsBot on valmis palvelukseen ---")

bot = TerasBot()

async def main():
    async with bot:
        token = os.getenv("DISCORD_TOKEN")
        if not token:
            print("❌ VIRHE: DISCORD_TOKEN puuttuu ympäristömuuttujista!")
            return
        await bot.start(token)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("👋 Botti sammutettu manuaalisesti.")
