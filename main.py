import discord
from discord.ext import commands
import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from google import genai

load_dotenv()

class TeräsBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.db = None
        self.config_col = None
        self.ai = None

    async def setup_hook(self):
        # 1. MongoDB
        uri = os.getenv("MONGODB_URI")
        if uri:
            try:
                client = AsyncIOMotorClient(uri)
                self.db = client["terasbot_db"]
                self.config_col = self.db["config"]
                print("✅ MongoDB alustettu.")
            except Exception as e:
                print(f"❌ MongoDB virhe: {e}")

        # 2. Gemini AI
        ai_key = os.getenv("GEMINI_API_KEY")
        if ai_key:
            self.ai = genai.Client(api_key=ai_key)
            print("✅ Gemini AI alustettu.")

        # 3. Cogs
        if os.path.exists("./cogs"):
            for filename in os.listdir("./cogs"):
                if filename.endswith(".py"):
                    await self.load_extension(f"cogs.{filename[:-3]}")
                    print(f"📦 Ladattu: {filename}")

        # 4. Sync
        await self.tree.sync()

    async def on_ready(self):
        print(f"🚀 {self.user} livenä!")
        
        # RESTART VAHVISTUS
        if self.db:
            restart_data = await self.db.restart_info.find_one({"_id": "last_restart"})
            if restart_data and restart_data.get("status") == "restarting":
                channel = self.get_channel(restart_data.get("channel_id"))
                if channel:
                    await channel.send(embed=discord.Embed(
                        description="✅ **Botti on käynnistynyt onnistuneesti uudelleen!**",
                        color=0x2ecc71
                    ))
                await self.db.restart_info.update_one({"_id": "last_restart"}, {"$set": {"status": "online"}})

        await self.change_presence(activity=discord.CustomActivity(name="🦾 TeräsBot AI | /ohje"))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not self.db: return True
        bl = await self.db.blacklist.find_one({"user_id": interaction.user.id})
        if bl:
            await interaction.response.send_message(f"🚫 Estetty. Syy: `{bl.get('syy')}`", ephemeral=True)
            return False
        return True

bot = TeräsBot()
bot.run(os.getenv("DISCORD_TOKEN"))
