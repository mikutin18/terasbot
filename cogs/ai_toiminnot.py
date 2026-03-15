import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
import json
import asyncio
from google import genai

try:
    import pytz
except ImportError:
    pytz = None

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käytetään main.py:ssä alustettua AI-clientia
        self.client = getattr(bot, 'ai', None)
        # PÄIVITETTY MALLI (vakaa versio 2026)
        self.model_name = "gemini-2.0-flash-001"

        if not self.client:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                try:
                    self.client = genai.Client(api_key=api_key)
                    print("✅ AI-Client alustettu moduulissa.")
                except Exception as e:
                    print(f"❌ AI-Client alustusvirhe: {e}")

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
        - Vastaa pelkästään puhtaassa JSON-muodossa
        - Kieli: suomi

        Esimerkki:
        {
        "question":"Mikä peli julkaistiin ensin?",
        "options":["Fortnite", "Minecraft", "Overwatch", "Apex Legends"]
        }
        """

        try:
            # Suoritetaan AI-haku asynkronisesti
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt
            )

            if not response or not response.text:
                return None

            text = response.text.strip()
            
            # Puhdistetaan markdown-koodit pois jos AI niitä antaa
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()

            return json.loads(text)
        except Exception as e:
            print(f"❌ AI-generointivirhe (Kysymys): {e}")
            return None

    # --- AUTOMAATTINEN LOOP ---
    @tasks.loop(minutes=30)
    async def daily_loop(self):
        await self.bot.wait_until_ready()
        
        # Varmistetaan että tietokanta on valmiina
        if not hasattr(self.bot, 'config_col') or self.bot.config_col is None:
            return

        # Aikavyöhykkeen hallinta
        if pytz:
            tz = pytz.timezone("Europe/Helsinki")
            now = datetime.datetime.now(tz)
        else:
            now = datetime.datetime.utcnow() + datetime.timedelta(hours=2)

        # Tarkistetaan onko kello 10:00 - 10:59 välillä
        if now.hour == 10:
            today = now.strftime("%Y-%m-%d")
            
            try:
                # Haetaan kaikki palvelimet, joille kanava on asetettu
                cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
                configs = await cursor.to_list(length=None)

                for config in configs:
                    # Estetään tuplapostaukset samana päivänä
                    if config.get("last_q_date") == today:
                        continue

                    guild = self.bot.get_guild(config.get("guild_id"))
                    if not guild:
                        continue

                    channel = guild.get_channel(int(config["daily_q_channel"]))
                    if not channel:
                        continue

                    data = await self.generoi_kysymys()
                    if not data or "options" not in data or len(data["options"]) < 4:
                        continue

                    question = data["question"]
                    options = data["options"]

                    emojis = ["🇦", "🇧", "🇨", "🇩"]
                    options_text = "\n".join([f"{emojis[i]} {opt}" for i, opt in enumerate(options)])

                    embed = discord.Embed(
                        title="🎮 Päivän Pelikysymys",
                        description=f"## {question}\n\n{options_text}",
                        color=0x9b59b6,
                        timestamp=discord.utils.utcnow()
                    )
                    embed.set_footer(text="TeräsBot AI • Vastaa reaktioilla")

                    try:
                        msg = await channel.send(embed=embed)
                        for e in emojis:
                            await msg.add_reaction(e)

                        # Merkitään päivä suoritetuksi tälle palvelimelle
                        await self.bot.config_col.update_one(
                            {"guild_id": guild.id},
                            {"$set": {"last_q_date": today}}
                        )
                    except Exception as send_error:
                        print(f"⚠️ Viestin lähetysvirhe: {send_error}")

            except Exception as e:
                print(f"❌ Virhe päivän kysymyksen suorituksessa: {e}")

    # --- KOMENNOT ---
    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava päivän pelikysymykselle")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if self.bot.config_col is not None:
            await self.bot.config_col.update_one(
                {"guild_id": interaction.guild.id},
                {"$set": {"daily_q_channel": str(kanava.id)}},
                upsert=True
            )
            await interaction.response.send_message(f"✅ Päivän pelikysymys lähetetään tästä lähtien kanavalle {kanava.mention} klo 10:00!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Tietokantavirhe.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
