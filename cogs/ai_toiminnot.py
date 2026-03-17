import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
import json
import asyncio
import google.generativeai as genai

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.muisti_raja = 10
        
        # Alustetaan Gemini
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
            print("✅ AI-toiminnot: Gemini alustettu.")
        else:
            self.model = None
            print("❌ AI-toiminnot: GEMINI_API_KEY puuttuu!")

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
        
        # Lisätään uudet viestit
        hist.append({"role": "user", "parts": [viesti]})
        hist.append({"role": "model", "parts": [vastaus]})
        
        # Pidetään historia rajoissa (esim. 10 viimeisintä vaihtoa)
        if len(hist) > self.muisti_raja * 2:
            hist = hist[-(self.muisti_raja * 2):]
            
        await self.bot.db.ai_muisti.update_one(
            {"user_id": user_id}, 
            {"$set": {"historia": hist}}, 
            upsert=True
        )

    async def generoi_kysymys(self):
        """Luo tekoälyllä päivän kysymyksen JSON-muodossa."""
        if not self.model: return None
        
        prompt = "Luo suomenkielinen päivän peliaiheinen kysymys. Vastaa VAIN JSON-muodossa: {\"question\": \"teksti\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
        
        try:
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt
            )
            text = response.text.strip()
            
            # Puhdistetaan mahdolliset markdown-koodiblokit
            if text.startswith("```"):
                text = text.split("json")[-1].strip("` \n")
            
            return json.loads(text)
        except Exception as e:
            print(f"❌ Kysymysvirhe: {e}")
            return None

    @tasks.loop(minutes=1)
    async def daily_loop(self):
        """Tarkistaa minuutin välein, onko aika lähettää kysymys."""
        await self.bot.wait_until_ready()
        now = datetime.datetime.now()
        current_time_str = now.strftime("%H:%M")
        today = now.strftime("%Y-%m-%d")

        # Etsitään kaikki palvelimet, joilla on kysymyskanava asetettu
        cursor = self.bot.config_col.find({"daily_q_channel": {"$exists": True}})
        
        async for config in cursor:
            # Skipataan, jos tänään on jo lähetetty
            if config.get("last_q_date") == today:
                continue
            
            target_time = config.get("daily_q_time", "10:00")
            
            if current_time_str == target_time:
                channel = self.bot.get_channel(int(config["daily_q_channel"]))
                if not channel: continue

                data = await self.generoi_kysymys()
                if not data: continue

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
                    
                    # Päivitetään tietokantaan lähetyspäivä
                    await self.bot.config_col.update_one(
                        {"_id": config["_id"]}, 
                        {"$set": {"last_q_date": today}}
                    )
                except Exception as e:
                    print(f"❌ Virhe lähetyksessä: {e}")

    @app_commands.command(name="kysy", description="Keskustele tekoälyn kanssa (muistaa aiemmat viestit)")
    async def ask(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        
        if not self.model:
            return await interaction.followup.send("❌ AI-ominaisuudet eivät ole käytössä.")

        # Haetaan muistihistoria tietokannasta
        muisti = await self.hae_muisti(interaction.user.id)
        
        try:
            # Luodaan chat-sessio muistilla
            chat = self.model.start_chat(history=muisti)
            
            response = await asyncio.to_thread(chat.send_message, kysymys)
            vastaus = response.text
            
            # Tallennetaan uusi viestipari muistiin
            await self.tallenna_muisti(interaction.user.id, kysymys, vastaus)
            
            # Lähetetään vastaus (huomioiden Discordin 2000 merkin raja)
            if len(vastaus) > 2000:
                for i in range(0, len(vastaus), 2000):
                    await interaction.followup.send(vastaus[i:i+2000])
            else:
                await interaction.followup.send(vastaus)
                
        except Exception as e:
            print(f"❌ Gemini-virhe: {e}")
            await interaction.followup.send("🤖 Hmm, nyt tuli oikosulku. Kokeile hetken päästä uudelleen.")

    @app_commands.command(name="aseta_kysymysaika", description="🕒 Aseta kellonaika päivän kysymykselle (esim. 09:30)")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_q_time(self, interaction: discord.Interaction, aika: str):
        try:
            datetime.datetime.strptime(aika, "%H:%M")
        except ValueError:
            return await interaction.response.send_message("❌ Väärä muoto! Käytä HH:MM (esim. 08:00).", ephemeral=True)

        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"daily_q_time": aika}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kysymykset lähetetään klo **{aika}**.")

    @app_commands.command(name="aseta_kysymyskanava", description="📍 Aseta kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_q_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"daily_q_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset ohjattu kanavalle {kanava.mention}.")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
