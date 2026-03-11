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
            # Lisätään järjestelmäohje jos sellainen on annettu
            full_prompt = f"{instruction}\n\nKysymys: {prompt}" if instruction else prompt
            response = await self.bot.loop.run_in_executor(
                None, lambda: self.model.generate_content(full_prompt)
            )
            return response.text
        except Exception as e:
            return f"❌ Virhe AI-vastauksessa: {e}"

    # --- AUTOMAATTISET PÄIVÄN KYSYMYKSET ---
    @tasks.loop(minutes=60)
    async def daily_loop(self):
        now = datetime.datetime.now()
        # Lähetetään kysymys joka aamu klo 09:00
        if now.hour == 9:
            # Etsitään kaikki palvelimet, joille kanava on asetettu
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

    @app_commands.command(name="aseta_paivankysymys", description="📍 Aseta kanava automaattisille kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_daily_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id}, 
            {"$set": {"daily_q_channel": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset lähetetään jatkossa kanavalle: {kanava.mention}")

    @app_commands.command(name="paivankysymys", description="🤔 Pyydä AI:lta päivän polttava kysymys heti")
    async def manual_daily_q(self, interaction: discord.Interaction):
        await interaction.response.defer()
        prompt = "Keksi mielenkiintoinen, syvällinen tai hauska päivän kysymys suomeksi. Vain yksi lyhyt kysymys."
        vastaus = await self.hanki_ai_vastaus(prompt)
        
        embed = discord.Embed(title="📅 Päivän Kysymys", description=vastaus, color=0x3498db)
        await interaction.followup.send(embed=embed)

    # --- AI ASETUKSET ---
    @app_commands.command(name="aseta_ai_kanava", description="💬 Kanava, jossa AI vastaa automaattisesti")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_ai_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id}, 
            {"$set": {"ai_channel": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ AI aktivoitu kanavalla: {kanava.mention}")

    @app_commands.command(name="ai_asetukset", description="⚙️ Muokkaa AI:n ohjeistusta")
    async def ai_settings(self, interaction: discord.Interaction, ohjeistus: str):
        # Käytetään aiemmin määritettyä owner_id:tä admin-cogista jos mahdollista, 
        # tai tarkistetaan admin-oikeudet
        if interaction.user.guild_permissions.administrator:
            await self.bot.config_col.update_one(
                {"guild_id": interaction.guild_id}, 
                {"$set": {"ai_instruction": ohjeistus}}, 
                upsert=True
            )
            await interaction.response.send_message(f"✅ AI-ohjeistus päivitetty palvelimelle.")
        else:
            await interaction.response.send_message("❌ Vain ylläpito voi muuttaa tätä.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
