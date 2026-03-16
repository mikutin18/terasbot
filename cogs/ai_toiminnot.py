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
        if self.bot.ai is None: return None
        prompt = (
            "Luo suomenkielinen peliaiheinen kysymys neljällä vaihtoehdolla. "
            "Vastaa VAIN JSON-muodossa: {\"question\": \"teksti\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
        )
        try:
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model=self.bot.ai_malli,
                contents=prompt
            )
            text = response.text.strip()
            if "```json" in text:
                text = text.split("```json")[-1].split("```")[0].strip()
            return json.loads(text)
        except Exception as e:
            print(f"❌ Kysymysvirhe ({self.bot.ai_malli}): {e}")
            return None

    @app_commands.command(name="kysy", description="🤖 Keskustele tekoälyn kanssa")
    async def kysy(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        if self.bot.ai is None:
            return await interaction.followup.send("❌ AI-yhteyttä ei ole muodostettu.")
        try:
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model=self.bot.ai_malli,
                contents=kysymys
            )
            await interaction.followup.send(response.text.strip()[:2000])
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

    # --- TÄMÄ PUUTTUI ---
    @app_commands.command(name="testaa_kysymys", description="🧪 Lähetä testi-kysymys heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_kysymys(self, interaction: discord.Interaction):
        await interaction.response.defer()
        data = await self.generoi_kysymys()
        
        if not data:
            return await interaction.followup.send(f"❌ Kysymyksen generointi epäonnistui.")

        embed = discord.Embed(
            title="🕹️ Päivän Pelikysymys (Testi)",
            description=f"**{data['question']}**",
            color=discord.Color.blue()
        )
        options_text = "\n".join([f"{i+1}️⃣ {opt}" for i, opt in enumerate(data['options'])])
        embed.add_field(name="Vaihtoehdot:", value=options_text, inline=False)
        
        msg = await interaction.followup.send(embed=embed)
        for emoji in ["1️⃣", "2️⃣", "3️⃣", "4️⃣"][:len(data['options'])]:
            await msg.add_reaction(emoji)
    # ----------------------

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
                    embed = discord.Embed(title="🕹️ Päivän Pelikysymys", description=data['question'], color=discord.Color.blue())
                    embed.add_field(name="Vaihtoehdot:", value="\n".join([f"{i+1}️⃣ {o}" for i, o in enumerate(data['options'])]))
                    msg = await ch.send(embed=embed)
                    for emoji in ["1️⃣", "2️⃣", "3️⃣", "4️⃣"][:len(data['options'])]: await msg.add_reaction(emoji)
                except: pass

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
