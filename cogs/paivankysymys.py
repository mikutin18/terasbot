import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import os
import aiohttp
import random

class PaivanKysymys(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lahetetty_tanaan = False
        self.kysymys_loop.start()

    def cog_unload(self):
        self.kysymys_loop.cancel()

    async def hae_ai_kysymys(self):
        """Pyytää Groqilta päivän kysymyksen."""
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return "Mikä on tavoitteesi tälle päivälle? ✨"

        system_instruction = (
            "Olet yhteisön keskustelun herättäjä. Keksi yksi mielenkiintoinen, hauska tai "
            "pohdintaa herättävä 'Päivän kysymys' suomeksi. Aihe vapaa. "
            "Pidä lyhyenä ja käytä emojeita. Vastaa PELKKÄ kysymys."
        )

        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "system", "content": system_instruction}],
            "temperature": 0.8
        }
        headers = {
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json"
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content'].strip()
        except:
            pass
        
        varalla = ["Mikä on paras peli jota olet pelannut? 🎮", "Paras tapa aloittaa aamu? ☕"]
        return random.choice(varalla)

    @tasks.loop(minutes=30)
    async def kysymys_loop(self):
        """Tarkistaa kellonajan ja lähettää kysymyksen klo 10:00."""
        await self.bot.wait_until_ready()
        nyt = datetime.datetime.now()
        
        if nyt.hour == 0:
            self.lahetetty_tanaan = False

        if nyt.hour == 10 and not self.lahetetty_tanaan:
            self.lahetetty_tanaan = True
            
            cursor = self.bot.config_col.find({"kysymys_kanava": {"$exists": True}})
            async for config in cursor:
                guild = self.bot.get_guild(int(config["guild_id"]))
                kanava = guild.get_channel(int(config["kysymys_kanava"])) if guild else None
                
                if kanava:
                    kysymys = await self.hae_ai_kysymys()
                    embed = discord.Embed(
                        title="📅 Päivän Kysymys",
                        description=f"### {kysymys}",
                        color=0x9b59b6,
                        timestamp=datetime.datetime.now()
                    )
                    embed.set_footer(text="Vastaa ja aloita keskustelu!")
                    await kanava.send(embed=embed)

    @app_commands.command(name="aseta_kysymyskanava", description="Aseta kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_kysymys_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kysymys_kanava": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(PaivanKysymys(bot))
