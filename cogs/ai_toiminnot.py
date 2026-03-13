import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
import json
from google import genai

try:
    import pytz
except ImportError:
    pytz = None

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käytetään main.py:ssä jo alustettua AI-clientia jos mahdollista
        # tai alustetaan uusi jos cog ladataan erikseen
        self.client = bot.ai if hasattr(bot, 'ai') else None
        self.model_name = "gemini-2.0-flash"

        if not self.client:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                self.client = genai.Client(api_key=api_key)
            else:
                print("⚠️ GEMINI_API_KEY puuttuu AIToiminnot-moduulista!")

        self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    # --- AI GENEROINTI ---
    async def generoi_kysymys(self):
        if not self.client:
            return None

        prompt = """
        Luo Discordiin päivän pelikysymys.
        Säännöt:
        - Kysymys liittyy videopeleihin
        - Tee 4 vastausvaihtoehtoa
        - Vastaa pelkästään puhtaassa JSON-muodossa ilman markdown-koodeja

        Esimerkki:
        {
        "question":"Mikä peli julkaistiin ensin?",
        "options":["Fortnite", "Minecraft", "Overwatch", "Apex Legends"]
        }
        """

        try:
            # Käytetään botin loopia, ettei AI-haku jäädytä koko bottia
            response = await self.bot.loop.run_in_executor(
                None,
                lambda: self.client.models.generate_content(
                    model=self.model_name, 
                    contents=prompt
                )
            )

            text = response.text.strip()
            # Puhdistetaan mahdolliset markdown-koodit jos AI niitä antaa
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()

            return json.loads(text)
        except Exception as e:
            print(f"❌ AI-generointivirhe: {e}")
            return None

    # --- AUTOMAATTINEN LOOP ---
    @tasks.loop(minutes=30)
    async def daily_loop(self):
        await self.bot.wait_until_ready()
        
        # Aikavyöhykkeen hallinta
        if pytz:
            tz = pytz.timezone("Europe/Helsinki")
            now = datetime.datetime.now(tz)
        else:
            now = datetime.datetime.utcnow() + datetime.timedelta(hours=2)

        # Tarkistetaan onko kello 10:00 - 10:30 välillä
        if now.hour == 10 and now.minute < 30:
            # Haetaan kaikki palvelimet, joille kanava on asetettu
            cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
            configs = await cursor.to_list(length=None)
            
            today = now.strftime("%Y-%m-%d")

            for config in configs:
                # Estetään tuplapostaukset
                if config.get("last_q_date") == today:
                    continue

                channel = self.bot.get_channel(int(config["daily_q_channel"]))
                if not channel:
                    continue

                data = await self.generoi_kysymys()
                if not data or "options" not in data:
                    continue

                question = data.get("question", "Virhe kysymyksen haussa")
                options = data.get("options", [])
                
                if len(options) < 4:
                    continue

                emojis = ["🇦", "🇧", "🇨", "🇩"]
                options_text = "\n".join([f"{emojis[i]} {opt}" for i, opt in enumerate(options)])

                embed = discord.Embed(
                    title="🎮 Päivän Pelikysymys",
                    description=f"### {question}\n\n{options_text}",
                    color=0x9b59b6,
                    timestamp=discord.utils.utcnow()
                )
                embed.set_footer(text="TeräsBot AI • Äänestä reaktioilla")

                try:
                    msg = await channel.send(embed=embed)
                    for e in emojis:
                        await msg.add_reaction(e)

                    # Merkitään päivä suoritetuksi tälle palvelimelle
                    await self.bot.config_col.update_one(
                        {"_id": config["_id"]},
                        {"$set": {"last_q_date": today}}
                    )
                except Exception as e:
                    print(f"❌ Virhe viestin lähetyksessä ({channel.guild.name}): {e}")

    # --- KOMENNOT ---
    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava päivän pelikysymykselle")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"daily_q_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän pelikysymys lähetetään kanavalle {kanava.mention} päivittäin!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
