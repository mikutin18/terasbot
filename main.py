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

        # Ladataan moduulit
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                try:
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    print(f"✅ Ladattu moduuli: {filename}")
                except Exception as e:
                    print(f"❌ Virhe moduulissa {filename}: {e}")

    async def on_ready(self):
        print(f"🚀 {self.user} on livenä")
        
        # --- PUHDISTUSOPERAATIO ---
        # Tämä koodi tyhjentää palvelimen omat komennot (tuplat)
        try:
            guild_id = 1474829281850032189 # Sinun palvelimesi ID
            guild = discord.Object(id=guild_id)
            
            # Tyhjennetään palvelimen lista ja synkronoidaan se tyhjäksi
            self.tree.clear_commands(guild=guild)
            await self.tree.sync(guild=guild)
            
            print(f"🧹 Tuplat siivottu palvelimelta {guild_id}!")
            print("💡 Muista painaa Ctrl + R Discordissa, jos tuplat näkyvät vielä.")
        except Exception as e:
            print(f"⚠️ Siivous epäonnistui: {e}")
        # --------------------------

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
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
