import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import json
import asyncio

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käynnistetään looppi, mutta se odottaa botin valmistumista
        if not self.daily_loop.is_running():
            self.daily_loop.start()

    def cog_unload(self):
        self.daily_loop.cancel()

    async def generoi_kysymys(self):
        """Luo kysymyksen AI:lla käyttäen vakaata mallinimeä."""
        if not self.bot.ai:
            return None
            
        prompt = "Luo suomenkielinen peliaiheinen kysymys. Vastaa VAIN JSON-muodossa: {\"question\": \"teksti\", \"options\": [\"v1\", \"v2\", \"v3\", \"v4\"]}"
        
        try:
            # Käytetään gemini-1.5-flash (uusi SDK lisää 'models/' automaattisesti)
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model="gemini-1.5-flash",
                contents=prompt
            )
            
            text = response.text.strip()
            # Puhdistetaan koodiblokit jos AI lisää niitä
            if "```json" in text:
                text = text.split("```json")[-1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[-1].split("```")[0].strip()
                
            return json.loads(text)
        except Exception as e:
            print(f"❌ Kysymysvirhe: {e}")
            return None

    @app_commands.command(name="aseta_kysymyskanava", description="⚙️ Aseta kanava päivän pelikysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if not self.bot.config_col:
            return await interaction.response.send_message("❌ Tietokantayhteyttä ei ole alustettu.", ephemeral=True)

        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kysymys_kanava": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset lähetetään jatkossa kanavalle {kanava.mention}", ephemeral=True)

    @app_commands.command(name="testaa_kysymys", description="🧪 Testaa kysymystä heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_kysymys(self, interaction: discord.Interaction):
        await interaction.response.defer()
        data = await self.generoi_kysymys()
        if not data:
            return await interaction.followup.send("❌ Kysymyksen generointi epäonnistui (404 tai API-virhe).")

        embed = discord.Embed(
            title="🕹️ Päivän Pelikysymys",
            description=f"**{data['question']}**",
            color=discord.Color.blue()
        )
        options_text = "\n".join([f"{i+1}️⃣ {opt}" for i, opt in enumerate(data['options'])])
        embed.add_field(name="Vaihtoehdot:", value=options_text, inline=False)
        
        msg = await interaction.followup.send(embed=embed)
        reaktiot = ["1️⃣", "2️⃣", "3️⃣", "4️⃣"]
        for emoji in reaktiot[:len(data['options'])]:
            await msg.add_reaction(emoji)

    @tasks.loop(hours=24)
    async def daily_loop(self):
        # TÄRKEÄ: Odotetaan että botti on päällä ja DB on valmis
        await self.bot.wait_until_ready()
        await asyncio.sleep(10) # Varmistusviive

        if not self.bot.config_col:
            return

        data = await self.generoi_kysymys()
        if not data:
            return

        cursor = self.bot.config_col.find({"kysymys_kanava": {"$exists": True}})
        async for cfg in cursor:
            channel = self.bot.get_channel(cfg['kysymys_kanava'])
            if channel:
                try:
                    embed = discord.Embed(title="🕹️ Päivän Pelikysymys", description=f"**{data['question']}**", color=discord.Color.blue())
                    options_text = "\n".join([f"{i+1}️⃣ {opt}" for i, opt in enumerate(data['options'])])
                    embed.add_field(name="Vaihtoehdot:", value=options_text, inline=False)
                    viesti = await channel.send(embed=embed)
                    for emoji in ["1️⃣", "2️⃣", "3️⃣", "4️⃣"][:len(data['options'])]:
                        await viesti.add_reaction(emoji)
                except Exception as e:
                    print(f"❌ Automaattilähetys epäonnistui: {e}")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
