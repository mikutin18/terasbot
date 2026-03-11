import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
import google.generativeai as genai
try:
    import pytz
except ImportError:
    pytz = None

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Alustetaan Gemini API
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
        else:
            self.model = None
            print("⚠️ GEMINI_API_KEY puuttuu Railwayn muuttujista!")
            
        self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    async def hanki_ai_vastaus(self, prompt: str, instruction: str = None):
        if not self.model:
            return "AI ei ole käytettävissä."
        
        try:
            full_prompt = f"Ohjeistus: {instruction}\n\nKäyttäjä: {prompt}" if instruction else prompt
            response = await self.bot.loop.run_in_executor(
                None, lambda: self.model.generate_content(full_prompt)
            )
            return response.text
        except Exception as e:
            return f"❌ Virhe AI-vastauksessa: {e}"

    # --- AUTOMAATTISET PÄIVÄN KYSYMYKSET SUOMEN AIKAAN ---
    @tasks.loop(minutes=30) # Tarkistetaan 30min välein tarkkuuden vuoksi
    async def daily_loop(self):
        # Määritetään Suomen aika
        if pytz:
            tz_helsinki = pytz.timezone('Europe/Helsinki')
            now = datetime.datetime.now(tz_helsinki)
        else:
            # Varajärjestelmä jos pytz puuttuu (oletetaan UTC+2)
            now = datetime.datetime.utcnow() + datetime.timedelta(hours=2)

        # Lähetetään kysymys tasan klo 10 (tarkistetaan myös minuutit, ettei lähetä kahdesti)
        if now.hour == 10 and now.minute < 30:
            cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
            async for config in cursor:
                # Tarkistetaan, onko tälle päivälle jo lähetetty kysymys (vältetään tuplat)
                today_str = now.strftime("%Y-%m-%d")
                if config.get("last_q_date") == today_str:
                    continue

                channel_id = config.get("daily_q_channel")
                channel = self.bot.get_channel(int(channel_id))
                
                if channel:
                    prompt = (
                        "Keksi mielenkiintoinen ja keskustelua herättävä päivän kysymys suomeksi. "
                        "Aiheen TÄYTYY liittyä videopeleihin, striimaamiseen, pelikulttuuriin tai tekniikkaan. "
                        "Vastaa vain yhdellä lyhyellä kysymyksellä."
                    )
                    
                    vastaus = await self.hanki_ai_vastaus(prompt)
                    
                    embed = discord.Embed(
                        title="🎮 Päivän Pelikysymys", 
                        description=f"### {vastaus}", 
                        color=0x9b59b6,
                        timestamp=discord.utils.utcnow()
                    )
                    embed.set_footer(text="TeräsBot AI | Suomen aikaa klo 10:00")
                    
                    await channel.send(embed=embed)
                    
                    # Merkitään päivä lähetetyksi tietokantaan
                    await self.bot.config_col.update_one(
                        {"_id": config["_id"]},
                        {"$set": {"last_q_date": today_str}}
                    )

    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava peli-kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id}, 
            {"$set": {"daily_q_channel": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kysymykset lähetetään kanavalle {kanava.mention} klo 10:00 Suomen aikaa.")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
