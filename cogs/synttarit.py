import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime

class Synttarit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.tarkistus_loop.start()

    def cog_unload(self):
        self.tarkistus_loop.cancel()

    @app_commands.command(name="synttarit_aseta", description="Aseta syntymäpäiväsi (PP.KK.)")
    async def aseta(self, it: discord.Interaction, pvm: str):
        try:
            datetime.datetime.strptime(pvm, "%d.%m.")
            await self.bot.db.synttarit.update_one(
                {"user_id": it.user.id},
                {"$set": {"pvm": pvm, "nimi": it.user.display_name}},
                upsert=True
            )
            await it.response.send_message(f"🎂 Syntymäpäiväsi {pvm} tallennettu!", ephemeral=True)
        except:
            await it.response.send_message("❌ Käytä muotoa PP.KK. (esim. 24.12.)", ephemeral=True)

    @app_commands.command(name="synttarit_kanava", description="📍 Aseta kanava onnitteluille")
    @app_commands.checks.has_permissions(administrator=True)
    async def kanava(self, it: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": it.guild.id},
            {"$set": {"synttari_kanava": kanava.id}},
            upsert=True
        )
        await it.response.send_message(f"✅ Onnittelut lähetetään kanavalle {kanava.mention}", ephemeral=True)

    @tasks.loop(hours=24)
    async def tarkistus_loop(self):
        await self.bot.wait_until_ready()
        tanaan = datetime.datetime.now().strftime("%d.%m.")
        
        # Haetaan kaikki palvelimet, joilla on kanava asetettu
        async for config in self.bot.config_col.find({"synttari_kanava": {"$exists": True}}):
            guild = self.bot.get_guild(config["guild_id"])
            if not guild: continue
            
            kanava = guild.get_channel(config["synttari_kanava"])
            if not kanava: continue

            # Haetaan tämän päivän sankarit
            async for sankari in self.bot.db.synttarit.find({"pvm": tanaan}):
                jasen = guild.get_member(sankari["user_id"])
                if jasen:
                    await kanava.send(f"🎊 Hyvää syntymäpäivää {jasen.mention}! 🎂")

async def setup(bot):
    await bot.add_cog(Synttarit(bot))
