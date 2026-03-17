import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
import json
import asyncio
from google import genai

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = getattr(bot, 'ai', None)
        self.muisti_raja = 10

        # Alustetaan Gemini v1-pakotuksella
        if not self.client:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                try:
                    self.client = genai.Client(
                        api_key=api_key,
                        http_options={'api_version': 'v1'}
                    )
                    print("✅ AI-toiminnot: Client alustettu (v1).")
                except Exception as e:
                    print(f"❌ AI-Client virhe: {e}")

        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    async def hae_muisti(self, user_id):
        if not hasattr(self.bot, 'db'): return []
        data = await self.bot.db.ai_muisti.find_one({"user_id": user_id})
        return data.get("historia", []) if data else []

    async def tallenna_muisti(self, user_id, viesti, vastaus):
        if not hasattr(self.bot, 'db'): return
        hist = await self.hae_muisti(user_id)
        hist.append({"role": "user", "parts": [{"text": viesti}]})
        hist.append({"role": "model", "parts": [{"text": vastaus}]})
        if len(hist) > self.muisti_raja * 2: hist = hist[-20:]
        await self.bot.db.ai_muisti.update_one({"user_id": user_id}, {"$set": {"historia": hist}}, upsert=True)

    async def generoi_kysymys(self):
        """Luo tekoälyllä päivän kysymyksen JSON-muodossa."""
        if not self.client: return None
        prompt = "Luo suomenkielinen päivän peliaiheinen kysymys. Vastaa VAIN JSON-muodossa: {\"question\": \"teksti\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model="gemini-1.5-flash",
                contents=prompt
            )
            text = response.text.strip()
            # Puhdistetaan JSON-vastaus
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            
            return json.loads(text)
        except Exception as e:
            print(f"❌ Kysymysvirhe: {e}")
            return None

    @tasks.loop(minutes=1)
    async def daily_loop(self):
        """Tarkistaa minuutin välein, onko jollain palvelimella aika lähettää kysymys."""
        await self.bot.wait_until_ready()
        now = datetime.datetime.now()
        current_time_str = now.strftime("%H:%M")
        today = now.strftime("%Y-%m-%d")

        # Etsitään palvelimet, joilla on kanava asetettu
        cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
        async for config in cursor:
            # Tarkistetaan onko kysymys jo lähetetty tänään
            if config.get("last_q_date") == today:
                continue
            
            # Haetaan palvelimen asetettu aika (oletus 10:00)
            target_time = config.get("daily_q_time", "10:00")
            
            if current_time_str == target_time:
                channel = self.bot.get_channel(int(config["daily_q_channel"]))
                if not channel: continue

                data = await self.generoi_hype_kysymys() # Käytetään parannettua generointia
                if not data: data = await self.generoi_kysymys() # Fallback

                if data and channel:
                    emojis = ["🇦", "🇧", "🇨", "🇩"]
                    opt_str = "\n".join([f"{emojis[i]} {opt}" for i, opt in enumerate(data["options"])])
                    embed = discord.Embed(
                        title="🎮 Päivän Kysymys", 
                        description=f"**{data['question']}**\n\n{opt_str}", 
                        color=0x3498db,
                        timestamp=discord.utils.utcnow()
                    )
                    embed.set_footer(text="Vastaa reagoimalla!")
                    
                    try:
                        msg = await channel.send(embed=embed)
                        for e in emojis: await msg.add_reaction(e)
                        
                        # Merkitään lähetetyksi
                        await self.bot.config_col.update_one(
                            {"_id": config["_id"]}, 
                            {"$set": {"last_q_date": today}}
                        )
                    except Exception as e:
                        print(f"❌ Virhe kysymyksen lähetyksessä: {e}")

    async def generoi_hype_kysymys(self):
        """Yrittää luoda vapaamuotoisemman kysymyksen AI:lla."""
        # Tähän voi lisätä hienosäätöä myöhemmin
        return await self.generoi_kysymys()

    @app_commands.command(name="kysy", description="Keskustele tekoälyn kanssa")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        historia = await self.hae_muisti(interaction.user.id)
        
        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model="gemini-1.5-flash",
                contents=kysymys
            )
            vastaus = response.text
            await self.tallenna_muisti(interaction.user.id, kysymys, vastaus)
            
            # Discord viestiraja 2000 merkkiä
            if len(vastaus) > 2000:
                for i in range(0, len(vastaus), 2000):
                    await interaction.followup.send(vastaus[i:i+2000])
            else:
                await interaction.followup.send(vastaus)
        except Exception as e:
            print(f"❌ Kysy-virhe: {e}")
            await interaction.followup.send("🤖 Tekniikka pätkii, kokeile kohta uudestaan.")

    @app_commands.command(name="aseta_kysymysaika", description="🕒 Aseta kellonaika päivän kysymykselle (esim. 09:30)")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_q_time(self, interaction: discord.Interaction, aika: str):
        # Validoiminen HH:MM muodossa
        try:
            datetime.datetime.strptime(aika, "%H:%M")
        except ValueError:
            return await interaction.response.send_message("❌ Väärä muoto! Käytä muotoa HH:MM (esim. 08:00 tai 15:45).", ephemeral=True)

        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"daily_q_time": aika}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset lähetetään jatkossa klo **{aika}**.")

    @app_commands.command(name="aseta_kysymyskanava", description="📍 Aseta kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_q_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"daily_q_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset lähetetään kanavalle {kanava.mention}.")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
