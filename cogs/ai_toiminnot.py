import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
from google import genai  # Uusi kirjasto
import json

try:
    import pytz
except ImportError:
    pytz = None

class AIToiminnot(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        api_key = os.getenv("GEMINI_API_KEY")

        if api_key:
            # Uusi tapa alustaa client
            self.client = genai.Client(api_key=api_key)
            self.model_name = "gemini-2.0-flash"
        else:
            self.client = None
            print("⚠️ GEMINI_API_KEY puuttuu!")

        self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    # -------------------------
    # AI GENEROINTI
    # -------------------------

    async def generoi_kysymys(self):
        if not self.client:
            return None

        prompt = """
Luo Discordiin päivän pelikysymys.
Säännöt:
- Kysymys liittyy videopeleihin
- Tee 4 vastausvaihtoehtoa
- Vastaa JSON muodossa

Esimerkki:
{
"question":"Mikä peli julkaistiin ensin?",
"options":[
"Fortnite",
"Minecraft",
"Overwatch",
"Apex Legends"
]
}
"""

        try:
            # Uusi asynkroninen tai executor-pohjainen kutsu
            # Huom: google-genai käyttää eri metodia sisällön luontiin
            response = await self.bot.loop.run_in_executor(
                None,
                lambda: self.client.models.generate_content(
                    model=self.model_name, 
                    contents=prompt
                )
            )

            text = response.text.strip()

            # Puhdistetaan markdown-muotoilu jos AI sisällyttää sen
            if text.startswith("```"):
                text = text.split("```json")[-1].split("```")[0].strip()

            data = json.loads(text)
            return data

        except Exception as e:
            print(f"AI virhe: {e}")
            return None

    # -------------------------
    # AUTOMAATTINEN LOOP
    # -------------------------

    @tasks.loop(minutes=30)
    async def daily_loop(self):
        if pytz:
            tz = pytz.timezone("Europe/Helsinki")
            now = datetime.datetime.now(tz)
        else:
            # Fallback jos pytz puuttuu
            now = datetime.datetime.utcnow() + datetime.timedelta(hours=2)

        # Tarkistetaan onko kello 10:00 - 10:30 välillä
        if now.hour == 10 and now.minute < 30:
            cursor = self.bot.config_col.find(
                {"daily_q_channel": {"$exists": True}}
            )

            async for config in cursor:
                today = now.strftime("%Y-%m-%d")

                if config.get("last_q_date") == today:
                    continue

                channel = self.bot.get_channel(int(config["daily_q_channel"]))
                if not channel:
                    continue

                data = await self.generoi_kysymys()
                if not data:
                    continue

                question = data.get("question", "Virhe kysymyksen haussa")
                options = data.get("options", [])
                
                if len(options) < 4:
                    continue

                emojis = ["🇦", "🇧", "🇨", "🇩"]
                options_text = ""
                for i, option in enumerate(options):
                    options_text += f"{emojis[i]} {option}\n"

                embed = discord.Embed(
                    title="🎮 Päivän Pelikysymys",
                    description=f"### {question}\n\n{options_text}",
                    color=0x9b59b6,
                    timestamp=discord.utils.utcnow()
                )

                embed.set_footer(text="TeräsBot AI • Äänestä reaktioilla")

                msg = await channel.send(embed=embed)

                for e in emojis:
                    await msg.add_reaction(e)

                # Päivitetään tietokantaan, ettei kysymystä lähetetä uudestaan tänään
                await self.bot.config_col.update_one(
                    {"_id": config["_id"]},
                    {"$set": {"last_q_date": today}}
                )

    # -------------------------
    # KOMENTO
    # -------------------------

    @app_commands.command(
        name="aseta_paivankysymys",
        description="📍 Aseta kanava päivän pelikysymykselle"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(
        self,
        interaction: discord.Interaction,
        kanava: discord.TextChannel
    ):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"daily_q_channel": str(kanava.id)}},
            upsert=True
        )

        await interaction.response.send_message(
            f"✅ Päivän pelikysymys lähetetään kanavalle {kanava.mention} klo 10:00."
        )

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
