import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import pytz

class Synttarit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.helsinki_tz = pytz.timezone('Europe/Helsinki')
        self.lahetetty_tanaan = None # Estää tuplaonnittelut saman tunnin sisällä
        self.tarkistus_loop.start()

    def cog_unload(self):
        self.tarkistus_loop.cancel()

    @tasks.loop(minutes=30) # Tarkistetaan tiheämmin, jotta klo 09 ei jää välistä
    async def tarkistus_loop(self):
        await self.bot.wait_until_ready()
        
        nyt = datetime.datetime.now(self.helsinki_tz)
        tanaan_pvm = nyt.strftime("%d.%m.")
        
        # Onnitellaan vain klo 09:00 ja vain kerran päivässä
        if nyt.hour == 9 and self.lahetetty_tanaan != tanaan_pvm:
            await self.onnittele_sankareita(tanaan_pvm)
            self.lahetetty_tanaan = tanaan_pvm

    async def onnittele_sankareita(self, pvm_str):
        # Etsitään kaikki palvelimet, joilla synttärikanava on asetettu
        async for config in self.bot.config_col.find({"synttari_kanava": {"$exists": True}}):
            guild = self.bot.get_guild(int(config["guild_id"]))
            if not guild: continue
            
            kanava = guild.get_channel(int(config["synttari_kanava"]))
            if not kanava: continue

            # Etsitään kaikki käyttäjät, joilla on synttärit tänään
            async for sankari_data in self.bot.db.synttarit.find({"pvm": pvm_str}):
                # get_member vaatii, että intents.members on päällä!
                jasen = guild.get_member(int(sankari_data["user_id"]))
                
                if jasen:
                    embed = discord.Embed(
                        title="🎊 Syntymäpäiväonnittelut!",
                        description=f"Hyvää syntymäpäivää {jasen.mention}! Toivottavasti päiväsi on täynnä kakkua ja koodia! 🎂✨",
                        color=0xff69b4
                    )
                    embed.set_thumbnail(url=jasen.display_avatar.url)
                    await kanava.send(content=jasen.mention, embed=embed)

    @app_commands.command(name="synttarit_aseta", description="Aseta syntymäpäiväsi (PP.KK. esim. 24.12.)")
    async def aseta(self, it: discord.Interaction, pvm: str):
        try:
            # Validoidaan päivämäärämuoto
            datetime.datetime.strptime(pvm, "%d.%m.")
            
            await self.bot.db.synttarit.update_one(
                {"user_id": str(it.user.id)},
                {"$set": {"pvm": pvm, "nimi": it.user.display_name}},
                upsert=True
            )
            await it.response.send_message(f"🎂 Syntymäpäiväsi **{pvm}** on tallennettu muistiini!", ephemeral=True)
        except ValueError:
            await it.response.send_message("❌ Väärä muoto! Käytä PP.KK. (esim. 15.05.)", ephemeral=True)

    @app_commands.command(name="synttarit_kanava", description="Aseta kanava syntymäpäiväonnitteluille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, it: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": str(it.guild.id)},
            {"$set": {"synttari_kanava": str(kanava.id)}},
            upsert=True
        )
        await it.response.send_message(f"✅ Synttärit juhlitaan jatkossa kanavalla {kanava.mention}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Synttarit(bot))
