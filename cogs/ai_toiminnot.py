import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
import google.generativeai as genai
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
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel("gemini-2.0-flash")
        else:
            self.model = None
            print("⚠️ GEMINI_API_KEY puuttuu!")

        self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    # -------------------------
    # AI GENEROINTI
    # -------------------------

    async def generoi_kysymys(self):

        if not self.model:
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

            response = await self.bot.loop.run_in_executor(
                None,
                lambda: self.model.generate_content(prompt)
            )

            text = response.text.strip()

            # Poistetaan mahdollinen markdown
            text = text.replace("```json", "").replace("```", "")

            data = json.loads(text)

            return data

        except Exception as e:
            print("AI virhe:", e)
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
            now = datetime.datetime.utcnow() + datetime.timedelta(hours=2)

        if now.hour == 10 and now.minute < 30:

            cursor = self.bot.config_col.find(
                {"daily_q_channel": {"$exists": True}}
            )

            async for config in cursor:

                today = now.strftime("%Y-%m-%d")

                if config.get("last_q_date") == today:
                    continue

                channel = self.bot.get_channel(
                    int(config["daily_q_channel"])
                )

                if not channel:
                    continue

                data = await self.generoi_kysymys()

                if not data:
                    continue

                question = data["question"]
                options = data["options"]

                emojis = ["🇦", "🇧", "🇨", "🇩"]

                text = ""
                for i, option in enumerate(options):
                    text += f"{emojis[i]} {option}\n"

                embed = discord.Embed(
                    title="🎮 Päivän Pelikysymys",
                    description=f"### {question}\n\n{text}",
                    color=0x9b59b6,
                    timestamp=discord.utils.utcnow()
                )

                embed.set_footer(
                    text="TeräsBot AI • Äänestä reaktioilla"
                )

                msg = await channel.send(embed=embed)

                for e in emojis:
                    await msg.add_reaction(e)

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
