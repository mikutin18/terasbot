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
        self.muisti_raja = 10

        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    async def hae_muisti(self, user_id):
        if not hasattr(self.bot, 'db') or self.bot.db is None: 
            return []
        data = await self.bot.db.ai_muisti.find_one({"user_id": user_id})
        return data.get("historia", []) if data else []

    async def tallenna_muisti(self, user_id, viesti, vastaus):
        if not hasattr(self.bot, 'db') or self.bot.db is None: 
            return
        hist = await self.hae_muisti(user_id)
        hist.append({"role": "user", "parts": [{"text": viesti}]})
        hist.append({"role": "model", "parts": [{"text": vastaus}]})
        if len(hist) > self.muisti_raja * 2: 
            hist = hist[-20:]
        await self.bot.db.ai_muisti.update_one(
            {"user_id": user_id}, 
            {"$set": {"historia": hist}}, 
            upsert=True
        )

    async def generoi_kysymys(self):
        """Luo peliaiheisen kysymyksen AI:lla."""
        if not hasattr(self.bot, 'ai') or self.bot.ai is None:
            return None
        
        prompt = "Luo suomenkielinen päivän peliaiheinen kysymys. Vastaa VAIN JSON-muodossa: {\"question\": \"teksti\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
        
        try:
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model="gemini-1.5-flash",
                contents=prompt
            )
            text = response.text.strip()
            if text.startswith("```"):
                text = text.strip("`").replace("json", "", 1).strip()
            return json.loads(text)
        except Exception as e:
            print(f"❌ Virhe kysymyksen generoinnissa: {e}")
            return None

    @app_commands.command(name="aseta_kysymyskanava", description="⚙️ Aseta kanava päivän pelikysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if self.bot.db is None:
            return await interaction.response.send_message("❌ Tietokantayhteyttä ei löydy.", ephemeral=True)

        await self.bot.db.config.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kysymys_kanava": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset lähetetään jatkossa kanavalle {kanava.mention}", ephemeral=True)

    @app_commands.command(name="testaa_kysymys", description="🧪 Lähetä testi-kysymys tälle kanavalle heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_kysymys(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        data = await self.generoi_kysymys()
        if not data:
            return await interaction.followup.send("❌ Kysymyksen generointi epäonnistui.")

        embed = discord.Embed(
            title="🕹️ TESTI: Päivän Pelikysymys",
            description=f"**{data['question']}**",
            color=discord.Color.green()
        )
        options_text = "\n".join([f"{i+1}️⃣ {opt}" for i, opt in enumerate(data['options'])])
        embed.add_field(name="Vaihtoehdot:", value=options_text, inline=False)
        
        viesti = await interaction.channel.send(embed=embed)
        reaktiot = ["1️⃣", "2️⃣", "3️⃣", "4️⃣"]
        for emoji in reaktiot[:len(data['options'])]:
            await viesti.add_reaction(emoji)
            
        await interaction.followup.send("✅ Testikysymys lähetetty!", ephemeral=True)

    @app_commands.command(name="kysy", description="🤖 Keskustele tekoälyn kanssa")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        if not hasattr(self.bot, 'ai') or self.bot.ai is None:
            return await interaction.followup.send("❌ AI ei ole käytettävissä.")

        try:
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model="gemini-1.5-flash",
                contents=kysymys
            )
            vastaus = response.text.strip()
            await self.tallenna_muisti(interaction.user.id, kysymys, vastaus)
            await interaction.followup.send(vastaus[:2000])
        except Exception as e:
            await interaction.followup.send(f"⚠️ Virhe: {e}")

    @tasks.loop(hours=24)
    async def daily_loop(self):
        if self.bot.db is None: return
        data = await self.generoi_kysymys()
        if not data: return

        cursor = self.bot.db.config.find({"kysymys_kanava": {"$exists": True}})
        async for config in cursor:
            channel = self.bot.get_channel(config.get("kysymys_kanava"))
            if channel:
                try:
                    embed = discord.Embed(title="🕹️ Päivän Pelikysymys", description=f"**{data['question']}**", color=discord.Color.blue())
                    options_text = "\n".join([f"{i+1}️⃣ {opt}" for i, opt in enumerate(data['options'])])
                    embed.add_field(name="Vaihtoehdot:", value=options_text, inline=False)
                    viesti = await channel.send(embed=embed)
                    for emoji in ["1️⃣", "2️⃣", "3️⃣", "4️⃣"][:len(data['options'])]:
                        await viesti.add_reaction(emoji)
                except: pass

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
