import discord
from discord import app_commands
from discord.ext import commands
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import logging

# Ladataan ympäristömuuttujat
load_dotenv()

class TeräsBot(commands.Bot):
    def __init__(self):
        # Intents.all() on hyvä, varmista että Discord Developer Portalissa on kaikki päällä
        intents = discord.Intents.all()
        super().__init__(
            command_prefix="!", 
            intents=intents,
            help_command=None # Voit poistaa tämän, jos haluat käyttää botin omaa help-komentoa
        )
        self.db = None
        self.config_col = None

    async def setup_hook(self):
        # MongoDB yhteys
        uri = os.getenv("MONGODB_URI")
        if uri:
            try:
                client = AsyncIOMotorClient(uri)
                # Testataan yhteys lyhyellä timeoutilla
                self.db = client["terasbot_db"]
                self.config_col = self.db["config"]
                print("✅ MongoDB yhteys alustettu.")
            except Exception as e:
                print(f"❌ MongoDB virhe: {e}")
        else:
            print("⚠️ MONGODB_URI puuttuu .env tiedostosta!")

        # Ladataan moduulit automaattisesti cogs-kansiosta
        if os.path.exists("./cogs"):
            for filename in os.listdir("./cogs"):
                if filename.endswith(".py"):
                    try:
                        await self.load_extension(f"cogs.{filename[:-3]}")
                        print(f"✅ Ladattu moduuli: {filename}")
                    except Exception as e:
                        print(f"❌ Virhe moduulissa {filename}: {e}")
        else:
            print("⚠️ 'cogs'-kansiota ei löytynyt!")

    async def on_ready(self):
        print("---")
        print(f"🚀 {self.user} on livenä (ID: {self.user.id})")
        print(f"🌍 Palvelimilla: {len(self.guilds)}")
        print("---")
        
        # Asetetaan botille tila
        await self.change_presence(
            activity=discord.Game(name="TeräsBot AI | /apu")
        )

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # Tarkistetaan onko tietokantayhteys olemassa
        if self.db is None:
            return True

        # Tarkistetaan onko käyttäjä blacklistillä
        blacklist = await self.db.blacklist.find_one({"_id": interaction.user.id})
        if blacklist:
            syy = blacklist.get("syy", "Ei määritettyä syytä.")
            embed = discord.Embed(
                title="🚫 Pääsy estetty",
                description=f"Sinut on estetty käyttämästä tätä bottia.\n\n**Syy:** `{syy}`",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return False
        return True

    # Lisätty virheen käsittely komennoille
    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        print(f"⚠️ Komentovirhe: {error}")

# Käynnistetään botti
if __name__ == "__main__":
    bot = TeräsBot()
    token = os.getenv("DISCORD_TOKEN")
    if token:
        bot.run(token)
    else:
        print("❌ Virhe: DISCORD_TOKEN puuttuu!")
