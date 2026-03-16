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
        self.muisti_raja = 10

        if not self.client:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                try:
                    # Alustetaan ilman kiinteää versiopakotusta, jos se aiheutti aiemmin häikkää
                    self.client = genai.Client(api_key=api_key)
                    print("✅ AI-Client alustettu (AIToiminnot).")
                except Exception as e:
                    print(f"❌ AI-Client alustusvirhe: {e}")

        self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    async def hae_muisti(self, user_id):
        if not hasattr(self.bot, 'db'): return []
        data = await self.bot.db.ai_muisti.find_one({"user_id": user_id})
        return data.get("historia", []) if data else []

    async def tallenna_muisti(self, user_id, kayttaja_viesti, ai_vastaus):
        if not hasattr(self.bot, 'db'): return
        historia = await self.hae_muisti(user_id)
        historia.append({"role": "user", "parts": [{"text": kayttaja_viesti}]})
        historia.append({"role": "model", "parts": [{"text": ai_vastaus}]})
        if len(historia) > self.muisti_raja * 2:
            historia = historia[-(self.muisti_raja * 2):]
        await self.bot.db.ai_muisti.update_one({"user_id": user_id}, {"$set": {"historia": historia}}, upsert=True)

    async def generoi_kysymys(self):
        if not self.client: return None
        prompt = "Luo suomenkielinen päivän pelikysymys JSON: {\"question\": \"teksti\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
        
        # Kokeillaan eri mallinimiä peräkkäin jos tulee 404
        mallit = ["gemini-1.5-flash", "models/gemini-1.5-flash", "gemini-1.5-flash-latest"]
        
        for malli in mallit:
            try:
                response = await asyncio.to_thread(self.client.models.generate_content, model=malli, contents=prompt)
                text = response.text.strip()
                if "```json" in text:
                    text = text.split("```json")[1].split("```")[0].strip()
                return json.loads(text)
            except Exception as e:
                if "404" in str(e):
                    continue
                print(f"❌ Kysymysvirhe ({malli}): {e}")
        
        return {"question": "Minkä pelisarjan päähenkilö on Master Chief?", "options": ["Halo", "Metroid", "Doom", "Mass Effect"]}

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
                    embed = discord.Embed(title="🎮 Päivän Pelikysymys", description=f"### {data['question']}\n\n{opt_text}", color=0x9b59b6)
                    msg = await channel.send(embed=embed)
                    for e in emojis: await msg.add_reaction(e)
                    await self.bot.config_col.update_one({"_id": config["_id"]}, {"$set": {"last_q_date": today}})

    @app_commands.command(name="kysy", description="🤖 Keskustele TeräsBotin kanssa")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        historia = await self.hae_muisti(interaction.user.id)
        
        mallit = ["gemini-1.5-flash", "models/gemini-1.5-flash"]
        vastaus = None
        
        for malli in mallit:
            try:
                chat = self.client.chats.create(model=malli, history=historia)
                response = await asyncio.to_thread(chat.send_message, kysymys)
                vastaus = response.text
                break
            except Exception as e:
                if "404" in str(e): continue
                vastaus = "⚠️ Tekniikka pätkii, yritä hetken päästä uudelleen."
        
        if vastaus:
            await self.tallenna_muisti(interaction.user.id, kysymys, vastaus)
            await interaction.followup.send(vastaus[:2000])

    @app_commands.command(name="unohda", description="🧹 Tyhjennä AI-muistisi")
    async def clear_memory(self, interaction: discord.Interaction):
        if hasattr(self.bot, 'db'):
            await self.bot.db.ai_muisti.delete_one({"user_id": interaction.user.id})
            await interaction.response.send_message("🧹 Muisti pyyhitty!", ephemeral=True)

    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava päivän kysymykselle")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"daily_q_channel": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
