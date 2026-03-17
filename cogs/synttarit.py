import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import pytz

class Synttarit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.helsinki_tz = pytz.timezone('Europe/Helsinki')
        self.tarkistus_loop.start()

    @tasks.loop(hours=1)
    async def tarkistus_loop(self):
        await self.bot.wait_until_ready()
        now = datetime.datetime.now(self.helsinki_tz)
        
        # Onnitellaan vain kerran päivässä klo 09:00
        if now.hour != 9: return
        
        tanaan = now.strftime("%d.%m.")
        async for config in self.bot.config_col.find({"synttari_kanava": {"$exists": True}}):
            guild = self.bot.get_guild(config["guild_id"])
            if not guild: continue
            
            kanava = guild.get_channel(config["synttari_kanava"])
            if not kanava: continue

            async for sankari in self.bot.db.synttarit.find({"pvm": tanaan}):
                jasen = guild.get_member(sankari["user_id"])
                if jasen:
                    await kanava.send(f"🎊 Hyvää syntymäpäivää {jasen.mention}! 🎂")

    @app_commands.command(name="synttarit_aseta", description="Aseta syntymäpäiväsi (PP.KK.)")
    async def aseta(self, it: discord.Interaction, pvm: str):
        try:
            datetime.datetime.strptime(pvm, "%d.%m.")
            await self.bot.db.synttarit.update_one(
                {"user_id": it.user.id},
                {"$set": {"pvm": pvm, "nimi": it.user.display_name}},
                upsert=True
            )
            await it.response.send_message(f"🎂 Syntymäpäiväsi {pvm} on tallennettu!", ephemeral=True)
        except ValueError:
            await it.response.send_message("❌ Käytä muotoa PP.KK. (esim. 24.12.)", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Synttarit(bot))
