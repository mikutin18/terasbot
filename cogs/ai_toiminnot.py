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

    async def generoi_kysymys(self):
        if not self.bot.ai: return None
        try:
            # Huom: mallin nimi ilman "models/"
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model="gemini-1.5-flash",
                contents="Luo suomenkielinen peliaiheinen kysymys. Vastaa VAIN JSON: {\"question\": \"...\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
            )
            text = response.text.strip()
            if "```" in text:
                text = text.split("```json")[-1].split("```")[0].strip()
            return json.loads(text)
        except Exception as e:
            print(f"❌ Kysymysvirhe: {e}")
            return None

    @app_commands.command(name="aseta_kysymyskanava", description="⚙️ Aseta kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if self.bot.config_col is None:
            return await interaction.response.send_message("❌ Tietokanta ei ole valmis.")
            
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kysymys_kanava": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

    @tasks.loop(hours=24)
    async def daily_loop(self):
        if self.bot.config_col is None: return
        data = await self.generoi_kysymys()
        if not data: return
        
        cursor = self.bot.config_col.find({"kysymys_kanava": {"$exists": True}})
        async for cfg in cursor:
            ch = self.bot.get_channel(cfg['kysymys_kanava'])
            if ch:
                embed = discord.Embed(title="🕹️ Päivän kysymys", description=data['question'], color=0x3498db)
                embed.add_field(name="Vaihtoehdot", value="\n".join(data['options']))
                msg = await ch.send(embed=embed)
                for e in ["1️⃣", "2️⃣", "3️⃣", "4️⃣"][:len(data['options'])]: await msg.add_reaction(e)

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
