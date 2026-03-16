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
        self.client = getattr(bot, 'ai', None)
        
        # KORJATTU: Standardi mallinimi (v1-version kanssa ei vaadi models/ etuliitettä välttämättä, mutta tämä on varma)
        self.model_name = "gemini-1.5-flash" 
        self.muisti_raja = 10  # Kuinka monta viestiä muistetaan per käyttäjä

        if not self.client:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                try:
                    # KORJATTU: Pakotetaan api_version='v1' vakauden takaamiseksi
                    self.client = genai.Client(api_key=api_key, http_options={'api_version': 'v1'})
                    print("✅ AI-Client alustettu AIToiminnot-moduulissa (v1).")
                except Exception as e:
                    print(f"❌ AI-Client alustusvirhe: {e}")

        self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    # --- APUFUNKTIOT MUISTILLE ---

    async def hae_muisti(self, user_id):
        """Hakee käyttäjän keskusteluhistorian tietokannasta."""
        if not hasattr(self.bot, 'db'): return []
        data = await self.bot.db.ai_muisti.find_one({"user_id": user_id})
        return data.get("historia", []) if data else []

    async def tallenna_muisti(self, user_id, kayttaja_viesti, ai_vastaus):
        """Tallentaa viestit ja pitää historian rajatussa koossa."""
        if not hasattr(self.bot, 'db'): return
        historia = await self.hae_muisti(user_id)
        
        historia.append({"role": "user", "parts": [{"text": kayttaja_viesti}]})
        historia.append({"role": "model", "parts": [{"text": ai_vastaus}]})
        
        if len(historia) > self.muisti_raja * 2:
            historia = historia[-(self.muisti_raja * 2):]
            
        await self.bot.db.ai_muisti.update_one(
            {"user_id": user_id},
            {"$set": {"historia": historia}},
            upsert=True
        )

    # --- AI GENEROINTI ---

    async def generoi_kysymys(self):
        """Luo JSON-muotoisen pelikysymyksen automaatiota varten."""
        if not self.client: return None
        
        prompt = (
            "Luo suomenkielinen päivän pelikysymys JSON-muodossa. "
            "JSON-rakenteen pitää olla tarkalleen: "
            "{\"question\": \"teksti\", \"options\": [\"vastaus1\", \"vastaus2\", \"vastaus3\", \"vastaus4\"]}. "
            "Vastaa vain JSON-koodilla ilman muuta tekstiä."
        )
        
        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt
            )
            text = response.text.strip()
            
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
                
            return json.loads(text)
        except Exception as e:
            print(f"❌ AI-kysymysvirhe ({self.model_name}): {e}")
            return {
                "question": "Minkä pelisarjan päähenkilö on Master Chief?",
                "options": ["Halo", "Metroid", "Doom", "Mass Effect"]
            }

    # --- AUTOMAATTINEN LOOP ---

    @tasks.loop(minutes=30)
    async def daily_loop(self):
        await self.bot.wait_until_ready()
        if not hasattr(self.bot, 'config_col'): return

        now = datetime.datetime.now(pytz.timezone("Europe/Helsinki")) if pytz else datetime.datetime.utcnow()
        if now.hour == 10:
            today = now.strftime("%Y-%m-%d")
            cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
            async for config in cursor:
                if config.get("last_q_date") == today: continue
                
                channel = self.bot.get_channel(int(config["daily_q_channel"]))
                data = await self.generoi_kysymys()
                if data and channel:
                    emojis = ["🇦", "🇧", "🇨", "🇩"]
                    opt_text = "\n".join([f"{emojis[i]} {opt}" for i, opt in enumerate(data["options"])])
                    embed = discord.Embed(
                        title="🎮 Päivän Pelikysymys", 
                        description=f"### {data['question']}\n\n{opt_text}", 
                        color=0x9b59b6,
                        timestamp=discord.utils.utcnow()
                    )
                    msg = await channel.send(embed=embed)
                    for e in emojis: await msg.add_reaction(e)
                    await self.bot.config_col.update_one({"_id": config["_id"]}, {"$set": {"last_q_date": today}})

    # --- KOMENNOT ---

    @app_commands.command(name="kysy", description="🤖 Keskustele TeräsBotin kanssa (muistaa aiemmat viestit)")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        lokit_cog = self.bot.get_cog('Lokit')
        if lokit_cog:
            try: await lokit_cog.log_ai_usage(interaction, kysymys)
            except: pass
        
        historia = await self.hae_muisti(interaction.user.id)
        
        try:
            chat = self.client.chats.create(model=self.model_name, history=historia)
            response = await asyncio.to_thread(chat.send_message, kysymys)
            vastaus = response.text

            await self.tallenna_muisti(interaction.user.id, kysymys, vastaus)

            if len(vastaus) > 2000:
                await interaction.followup.send(vastaus[:1990] + "...")
            else:
                await interaction.followup.send(vastaus)
        except Exception as e:
            print(f"❌ Kysy-virhe ({self.model_name}): {e}")
            await interaction.followup.send(f"⚠️ Pieni tekninen häiriö AI-yhteydessä. Yritä hetken päästä uudelleen.")

    @app_commands.command(name="unohda", description="🧹 Tyhjennä AI-muistisi")
    async def clear_memory(self, interaction: discord.Interaction):
        if hasattr(self.bot, 'db'):
            await self.bot.db.ai_muisti.delete_one({"user_id": interaction.user.id})
            await interaction.response.send_message("🧹 Muisti pyyhitty! Aloitetaan alusta.", ephemeral=True)

    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava päivän kysymykselle")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"daily_q_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="testaa_kysymys", description="🧪 Testaa AI:n kysymystä heti")
    async def test_q(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        data = await self.generoi_kysymys()
        if data:
            emojis = ["🇦", "🇧", "🇨", "🇩"]
            opt_text = "\n".join([f"{emojis[i]} {opt}" for i, opt in enumerate(data["options"])])
            embed = discord.Embed(title="🧪 Päivän Kysymys (Testi)", description=f"### {data['question']}\n\n{opt_text}", color=0xe74c3c)
            msg = await interaction.channel.send(embed=embed)
            for e in emojis: await msg.add_reaction(e)
            await interaction.followup.send("✅ Testi lähetetty.")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
