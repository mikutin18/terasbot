import discord
from discord.ext import commands, tasks
from discord import app_commands
import datetime
import random
import asyncio

class PaivanKysymys(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lahetetty_tanaan = False
        self.kysymys_loop.start()

    def cog_unload(self):
        self.kysymys_loop.cancel()

    async def hae_ai_kysymys(self):
        """Pyytää Geminiltä päivän kysymyksen."""
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = (
                    "Toimi yhteisön keskustelun herättäjänä. Keksi yksi mielenkiintoinen, hauska tai "
                    "pohdintaa herättävä 'Päivän kysymys' suomeksi. Aihe vapaa (pelit, elämä, teknologia). "
                    "Pidä lyhyenä ja käytä emojeita. Älä käytä tervehdyksiä, vain itse kysymys."
                )
                response = self.bot.ai.models.generate_content(
                    model=self.bot.ai_malli, 
                    contents=prompt
                )
                return response.text.strip()
            except Exception as e:
                print(f"⚠️ AI-virhe kysymyksessä: {e}")
        
        return "Mikä on ollut viikkosi paras hetki? 😊"

    @tasks.loop(minutes=30)
    async def kysymys_loop(self):
        """Tarkistaa kellonajan ja lähettää kysymyksen klo 10:00."""
        await self.bot.wait_until_ready()
        
        nyt = datetime.datetime.now()
        
        # Lähetetään kysymys aamulla klo 10:00 - 10:30 välillä
        if nyt.hour == 10 and not self.lahetetty_tanaan:
            # Haetaan kanava DB:stä
            config = await self.bot.config_col.find_one({"guild_id": "global_config"})
            
            if config and "kysymys_kanava" in config:
                kanava = self.bot.get_channel(int(config["kysymys_kanava"]))
                if kanava:
                    kysymys = await self.hae_ai_kysymys()
                    
                    embed = discord.Embed(
                        title="📅 Päivän Kysymys",
                        description=f"### {kysymys}",
                        color=0x9b59b6
                    )
                    embed.set_footer(text="Vastaa alle ja osallistu keskusteluun!")
                    
                    await kanava.send(embed=embed)
                    self.lahetetty_tanaan = True
                    print("✅ Päivän kysymys lähetetty onnistuneesti.")
            else:
                print("⚠️ Päivän kysymys: Kanavaa ei ole asetettu (/aseta_kysymyskanava)")

        # Nollataan flag keskiyöllä
        if nyt.hour == 0:
            self.lahetetty_tanaan = False

    @app_commands.command(name="aseta_kysymyskanava", description="Valitse kanava automaattisille kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.defer(ephemeral=True)
        
        await self.bot.config_col.update_one(
            {"guild_id": "global_config"},
            {"$set": {"kysymys_kanava": kanava.id}},
            upsert=True
        )
        
        await interaction.followup.send(f"✅ Päivän kysymykset lähetetään jatkossa kanavalle: {kanava.mention}")

    @app_commands.command(name="kysymys_testi", description="Luo päivän kysymys välittömästi (vain testaus)")
    @app_commands.checks.has_permissions(administrator=True)
    async def kysymys_testi(self, interaction: discord.Interaction):
        await interaction.response.defer()
        kysymys = await self.hae_ai_kysymys()
        
        embed = discord.Embed(title="📅 Päivän Kysymys (Testi)", description=kysymys, color=0x9b59b6)
        await interaction.followup.send(embed=embed)

async def setup(bot):
    await bot.add_cog(PaivanKysymys(bot))
