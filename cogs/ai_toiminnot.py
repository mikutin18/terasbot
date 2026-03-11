import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
import google.generativeai as genai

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
        """Yleinen apufunktio AI-vastausten hakemiseen."""
        if not self.model:
            return "AI ei ole käytettävissä (API-avain puuttuu)."
        
        try:
            # Muotoillaan prompt ohjeistuksen kanssa
            full_prompt = f"Ohjeistus: {instruction}\n\nKäyttäjä: {prompt}" if instruction else prompt
            
            # Suoritetaan generointi taustalla, jotta botti ei jäädy
            response = await self.bot.loop.run_in_executor(
                None, lambda: self.model.generate_content(full_prompt)
            )
            return response.text
        except Exception as e:
            return f"❌ Virhe AI-vastauksessa: {e}"

    # --- AUTOMAATTINEN VASTAAMINEN ---
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # Älä vastaa botteille tai jos viesti on komento
        if message.author.bot or message.content.startswith(self.bot.command_prefix):
            return

        # Haetaan palvelimen asetukset tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": message.guild.id})
        if not config:
            return

        ai_channel_id = config.get("ai_channel")
        
        # Jos viesti tuli AI-kanavalle
        if ai_channel_id and str(message.channel.id) == ai_channel_id:
            async with message.channel.typing():
                instruction = config.get("ai_instruction", "Olet avulias ja ystävällinen TeräsBot-tekoälyavustaja.")
                vastaus = await self.hanki_ai_vastaus(message.content, instruction)
                
                # Jos vastaus on liian pitkä Discordiin (yli 2000 merkkiä)
                if len(vastaus) > 2000:
                    vastaus = vastaus[:1990] + "..."
                    
                await message.reply(vastaus)

    # --- AUTOMAATTISET PÄIVÄN KYSYMYKSET ---
    @tasks.loop(minutes=60)
    async def daily_loop(self):
        now = datetime.datetime.now()
        if now.hour == 9:
            cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
            async for config in cursor:
                channel_id = config.get("daily_q_channel")
                channel = self.bot.get_channel(int(channel_id))
                
                if channel:
                    prompt = "Keksi mielenkiintoinen, syvällinen tai hauska päivän kysymys suomeksi keskustelun herättämiseksi. Vain yksi lyhyt kysymys."
                    vastaus = await self.hanki_ai_vastaus(prompt)
                    
                    embed = discord.Embed(
                        title="📅 Päivän Kysymys", 
                        description=vastaus, 
                        color=0x3498db,
                        timestamp=discord.utils.utcnow()
                    )
                    embed.set_footer(text="TeräsBot AI | Päivän Kysymys")
                    await channel.send(embed=embed)

    # --- KOMENNOT ---
    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava automaattisille kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id}, 
            {"$set": {"daily_q_channel": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset lähetetään jatkossa kanavalle: {kanava.mention}")

    @app_commands.command(name="aseta_ai_kanava", description="💬 Kanava, jossa AI vastaa automaattisesti kaikkiin viesteihin")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_ai_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id}, 
            {"$set": {"ai_channel": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ AI aktivoitu kanavalla: {kanava.mention}. Botti vastaa nyt kaikille tällä kanavalla!")

    @app_commands.command(name="ai_ohjeistus", description="⚙️ Muokkaa botin persoonallisuutta tällä palvelimella")
    @app_commands.describe(ohjeistus="Esim. 'Vastaa kuin merirosvo' tai 'Ole lyhytsanainen asiantuntija'")
    @app_commands.checks.has_permissions(administrator=True)
    async def ai_settings(self, interaction: discord.Interaction, ohjeistus: str):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id}, 
            {"$set": {"ai_instruction": ohjeistus}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ AI-ohjeistus päivitetty: `{ohjeistus}`")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
