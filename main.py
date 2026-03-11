import discord
from discord import app_commands
from discord.ext import commands
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

class TeräsBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix="!", intents=intents)
        self.db = None
        self.config_col = None

    async def setup_hook(self):
        # MongoDB yhteys
        uri = os.getenv("MONGODB_URI")
        if uri:
            client = AsyncIOMotorClient(uri)
            self.db = client["terasbot_db"]
            self.config_col = self.db["config"]
            print("✅ MongoDB yhteys alustettu.")

        # Ladataan moduulit automaattisesti cogs-kansiosta
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    print(f"✅ Ladattu moduuli: {filename}")
                except Exception as e:
                    print(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        print(f"🚀 {self.user} on livenä")
        # Globaali synkronointi on jo tehty, joten emme aja sitä tässä automaattisesti
        # näin vältämme tuplakomentojen syntymisen uudelleen.

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # Tarkistetaan onko käyttäjä blacklistillä ennen komennon suorittamista
        if self.db is None:
            return True

        blacklist = await self.db.blacklist.find_one({"_id": interaction.user.id})
        if blacklist:
            syy = blacklist.get("syy", "Ei määritettyä syytä.")
            embed = discord.Embed(
                title="🚫 Pääsy estetty",
                description=f"Sinut on estetty käyttämästä tätä bottia.\n**Syy:** {syy}",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return False
        return True

bot = TeräsBot()
bot.run(os.getenv("DISCORD_TOKEN"))
