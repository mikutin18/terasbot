import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import json
import asyncio

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    async def generoi_kysymys(self):
        """Luo peliaiheisen kysymyksen käyttäen botin dynaamisesti valitsemaa mallia."""
        if self.bot.ai is None:
            return None
            
        prompt = (
            "Luo suomenkielinen peliaiheinen kysymys neljällä vaihtoehdolla. "
            "Vastaa VAIN puhtaassa JSON-muodossa ilman selityksiä: "
            "{\"question\": \"teksti\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
        )
        
        try:
            # Käytetään botin setup_hookissa löytämää mallia (models/gemini-2.5-flash)
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model=self.bot.ai_malli,
                contents=prompt
            )
            
            text = response.text.strip()
            # Siivotaan mahdolliset markdown-koodiblokit
            if "```json" in text:
                text = text.split("```json")[-1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[-1].split("```")[0].strip()
                
            return json.loads(text)
        except Exception as e:
            print(f"❌ Kysymysvirhe ({self.bot.ai_malli}): {e}")
            return None

    @app_commands.command(name="aseta_kysymyskanava", description="⚙️ Aseta kanava päivän pelikysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if self.bot.config_col is None:
            return await interaction.response.send_message("❌ Tietokantayhteys ei ole valmis.", ephemeral=True)

        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kysymys_kanava": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset lähetetään kanavalle {kanava.mention}", ephemeral=True)

    @app_commands.command(name="testaa_kysymys", description="🧪 Lähetä testi-kysymys heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_kysymys(self, interaction: discord.Interaction):
        await interaction.response.defer()
        data = await self.generoi_kysymys()
        
        if not data:
            return await interaction.followup.send(f"❌ Kysymyksen generointi epäonnistui (Malli: {self.bot.ai_malli}).")

        embed = discord.Embed(
            title="🕹️ Päivän Pelikysymys",
            description=f"**{data['question']}**",
            color=discord.Color.blue(),
            timestamp=datetime.datetime.now()
        )
        options_text = "\n".join([f"{i+1}️⃣ {opt}" for i, opt in enumerate(data['options'])])
        embed.add_field(name="Vaihtoehdot:", value=options_text, inline=False)
        
        msg = await interaction.followup.send(embed=embed)
        
        reaktiot = ["1️⃣", "2️⃣", "3️⃣", "4️⃣"]
        for emoji in reaktiot[:len(data['options'])]:
            await msg.add_reaction(emoji)

    @tasks.loop(hours=24)
    async def daily_loop(self):
        """Automaattinen lähetys kaikille konfiguroiduille kanaville."""
        await self.bot.wait_until_ready()
        if self.bot.config_col is None:
            return

        data = await self.generoi_kysymys()
        if not data:
            return

        cursor = self.bot.config_col.find({"kysymys_kanava": {"$exists": True}})
        async for cfg in cursor:
            channel = self.bot.get_channel(cfg['kysymys_kanava'])
            if channel:
                try:
                    embed = discord.Embed(
                        title="🕹️ Päivän Pelikysymys", 
                        description=f"**{data['question']}**", 
                        color=discord.Color.blue()
                    )
                    options_text = "\n".join([f"{i+1}️⃣ {opt}" for i, opt in enumerate(data['options'])])
                    embed.add_field(name="Vaihtoehdot:", value=options_text, inline=False)
                    
                    viesti = await channel.send(embed=embed)
                    for emoji in ["1️⃣", "2️⃣", "3️⃣", "4️⃣"][:len(data['options'])]:
                        await viesti.add_reaction(emoji)
                except Exception as e:
                    print(f"❌ Lähetysvirhe palvelimella {cfg.get('guild_id')}: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
