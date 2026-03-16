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
        """Generoi kysymyksen tekoälyllä ja puhdistaa JSON-vastauksen varmasti."""
        if not hasattr(self.bot, 'ai') or self.bot.ai is None: 
            return None
            
        prompt = (
            "Luo LYHYT suomenkielinen peliaiheinen kysymys ja 4 vastausvaihtoehtoa.\n"
            "Vastaa TIUKASTI vain JSON-muodossa ilman markdown-koodeja tai selityksiä.\n"
            "MUOTO: {\"question\": \"teksti\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
        )
        
        try:
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    self.bot.ai.models.generate_content,
                    model=self.bot.ai_malli,
                    contents=prompt,
                    config={
                        'temperature': 0.1,
                        'max_output_tokens': 400
                    }
                ), timeout=15.0)

            raw_text = response.text.strip()
            match = re.search(r'\{.*\}', raw_text, re.DOTALL)
            
            if not match:
                if '{"question":' in raw_text:
                    raw_text += ' ["A", "B", "C", "D"]}' if '"options":' in raw_text else ', "options": ["A", "B", "C", "D"]}'
                    match = re.search(r'\{.*\}', raw_text, re.DOTALL)
                
                if not match:
                    print(f"⚠️ AI ei palauttanut kelvollista JSONia.")
                    return None
            
            clean_json = match.group(0)
            
            try:
                data = json.loads(clean_json)
                if 'question' in data and 'options' in data:
                    return data
            except json.JSONDecodeError:
                try:
                    return ast.literal_eval(clean_json)
                except:
                    return None
                
        except Exception as e:
            print(f"❌ Kysymysvirhe: {e}")
            return None

    @app_commands.command(name="kysy", description="🤖 Keskustele tekoälyn kanssa")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        """Keskustele tekoälyn kanssa ilman geneerisiä robottivastauksia."""
        await interaction.response.defer(thinking=True)
        if self.bot.ai is None:
            return await interaction.followup.send("❌ AI-yhteyttä ei ole muodostettu.")
        
        # Tiukka ohjeistus persoonalliseen vastaukseen
        ohjeistettu_kysymys = (
            "Vastaa seuraavaan kysymykseen suoraan ja persoonallisesti. "
            "ÄLÄ mainitse olevasi tekoäly, kielimalli tai ettet voi kokea tunteita. "
            "Älä selitä rajoituksiasi tai fyysisen olemuksesi puutetta. "
            "Vastaa asiantuntevasti ja ytimekkäästi: \n\n"
        ) + kysymys

        try:
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    self.bot.ai.models.generate_content,
                    model=self.bot.ai_malli,
                    contents=ohjeistettu_kysymys
                ), timeout=25.0)
            
            vastaus = response.text.strip()
            
            # Automaattinen siivous kielletyille fraaseille
            kielletyt = [
                "Olen tekoäly", "En voi fyysisesti", "Minulla ei ole tunteita", 
                "Tekoälynä en", "Minulla ei ole omaa tahtoa", "Kielimallina"
            ]
            for fraasi in kielletyt:
                if vastaus.lower().startswith(fraasi.lower()):
                    vastaus = re.sub(f"^{fraasi}[:,\s\.]*", "", vastaus, flags=re.IGNORECASE).strip()
            
            # Varmistetaan että vastaus alkaa isolla alkukirjaimella siivouksen jälkeen
            if vastaus:
                vastaus = vastaus[0].upper() + vastaus[1:]

            await interaction.followup.send(vastaus[:2000])
            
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
            return await interaction.followup.send("❌ Kysymyksen generointi epäonnistui.")

        embed = discord.Embed(
            title="🕹️ Päivän Pelikysymys",
            description=f"**{data['question']}**",
            color=0x3498db
        )
        opts = data.get('options', ["Ei vaihtoehtoja"])
        options_text = "\n".join([f"{i+1}️⃣ {opt}" for i, opt in enumerate(opts)])
        
        embed.add_field(name="Vaihtoehdot:", value=options_text, inline=False)
        embed.set_footer(text="Vastaa reagoimalla vastaavaan numeroon!")
        
        msg = await interaction.followup.send(embed=embed)
        
        emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣"]
        for i in range(len(opts)):
            if i < 4:
                try: await msg.add_reaction(emojis[i])
                except: continue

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
                    opts = data.get('options', [])
                    embed.add_field(name="Vaihtoehdot:", value="\n".join([f"{i+1}️⃣ {o}" for i, o in enumerate(opts)]))
                    msg = await ch.send(embed=embed)
                    for emoji in ["1️⃣", "2️⃣", "3️⃣", "4️⃣"][:len(opts)]: 
                        await msg.add_reaction(emoji)
                except: continue

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
