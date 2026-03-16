import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import json
import asyncio
import ast
import re

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    async def generoi_kysymys(self):
        """Generoi kysymyksen tekoälyllä ja siivoaa vastauksen aggressiivisesti."""
        if not hasattr(self.bot, 'ai') or self.bot.ai is None: 
            return None
            
        prompt = (
            "Luo suomenkielinen peliaiheinen kysymys ja 4 vastausvaihtoehtoa.\n"
            "PALAUTA VAIN PUHDAS JSON-OBJEKTI. Älä selitä. Älä käytä markdown-koodiblokkeja.\n"
            "MUOTO: {\"question\": \"teksti\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
        )
        
        try:
            # Käytetään erittäin matalaa temperaturea ja sallitaan tarpeeksi tokeneita
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    self.bot.ai.models.generate_content,
                    model=self.bot.ai_malli,
                    contents=prompt,
                    config={
                        'temperature': 0.0,  # Täysin looginen, vähiten virheitä
                        'max_output_tokens': 300
                    }
                ), timeout=15.0)

            raw_text = response.text.strip()
            
            # 1. Etsitään JSON-rakenne tekstin seasta regeksillä (varmuuden vuoksi)
            match = re.search(r'\{.*\}', raw_text, re.DOTALL)
            if not match:
                print(f"⚠️ AI ei palauttanut JSON-rakennetta: {raw_text[:100]}")
                return None
            
            clean_json = match.group(0)
            
            # 2. Yritetään standardia JSON-lukua
            try:
                return json.loads(clean_json)
            except json.JSONDecodeError:
                # 3. Jos JSON on rikki (esim. unterminated string), yritetään ast.literal_evalia
                # Se sietää paremmin heittomerkkejä
                try:
                    return ast.literal_eval(clean_json)
                except:
                    print(f"❌ JSON-korjaus epäonnistui. Teksti oli: {clean_json}")
                    return None
                
        except Exception as e:
            print(f"❌ Kysymysvirhe ({self.bot.ai_malli}): {e}")
            return None

    @app_commands.command(name="kysy", description="🤖 Keskustele tekoälyn kanssa")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer(thinking=True)
        if self.bot.ai is None:
            return await interaction.followup.send("❌ AI-yhteyttä ei ole muodostettu.")
        
        try:
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    self.bot.ai.models.generate_content,
                    model=self.bot.ai_malli,
                    contents=kysymys
                ), timeout=25.0)
            
            await interaction.followup.send(response.text.strip()[:2000])
        except asyncio.TimeoutError:
            await interaction.followup.send("⚠️ Tekoälyltä kesti liian kauan vastata.")
        except Exception as e:
            await interaction.followup.send(f"⚠️ Virhe keskustelussa: {e}")

    @app_commands.command(name="aseta_kysymyskanava", description="⚙️ Aseta kanava päivän pelikysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if self.bot.config_col is None:
            return await interaction.response.send_message("❌ DB-yhteyttä ei ole.", ephemeral=True)
        
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kysymys_kanava": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="testaa_kysymys", description="🧪 Lähetä testi-kysymys heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_kysymys(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        
        data = await self.generoi_kysymys()
        
        if not data or 'question' not in data:
            return await interaction.followup.send("❌ Kysymyksen generointi epäonnistui. AI antoi virheellistä koodia.")

        embed = discord.Embed(
            title="🕹️ Päivän Pelikysymys",
            description=f"**{data['question']}**",
            color=0x3498db
        )
        options_text = "\n".join([f"{i+1}️⃣ {opt}" for i, opt in enumerate(data['options'])])
        embed.add_field(name="Vaihtoehdot:", value=options_text, inline=False)
        embed.set_footer(text="Vastaa reagoimalla!")
        
        msg = await interaction.followup.send(embed=embed)
        
        emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣"]
        for i in range(len(data['options'])):
            if i < 4:
                await msg.add_reaction(emojis[i])

    @tasks.loop(hours=24)
    async def daily_loop(self):
        await self.bot.wait_until_ready()
        if self.bot.config_col is None: return
        
        data = await self.generoi_kysymys()
        if not data: return
        
        cursor = self.bot.config_col.find({"kysymys_kanava": {"$exists": True}})
        async for cfg in cursor:
            ch = self.bot.get_channel(cfg['kysymys_kanava'])
            if ch:
                try:
                    embed = discord.Embed(title="🕹️ Päivän Pelikysymys", description=data['question'], color=0x3498db)
                    embed.add_field(name="Vaihtoehdot:", value="\n".join([f"{i+1}️⃣ {o}" for i, o in enumerate(data['options'])]))
                    msg = await ch.send(embed=embed)
                    for emoji in ["1️⃣", "2️⃣", "3️⃣", "4️⃣"][:len(data['options'])]: 
                        await msg.add_reaction(emoji)
                except: continue

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
