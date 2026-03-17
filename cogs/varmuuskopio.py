import discord
from discord.ext import commands, tasks
import json
import io
import datetime

class Varmuuskopio(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.backup_loop.start()

    def cog_unload(self):
        self.backup_loop.cancel()

    async def get_owner(self):
        """Hakee botin omistajan dynaamisesti."""
        if not hasattr(self.bot, 'owner_id') or self.bot.owner_id is None:
            app_info = await self.bot.application_info()
            self.bot.owner_id = app_info.owner.id
        return await self.bot.fetch_user(self.bot.owner_id)

    @tasks.loop(hours=24)
    async def backup_loop(self):
        """Luo varmuuskopion kaikista kokoelmista ja lähettää sen omistajalle."""
        await self.bot.wait_until_ready()
        
        if not hasattr(self.bot, 'db') or self.bot.db is None:
            print("⚠️ Varmuuskopiointi epäonnistui: Tietokantayhteyttä ei ole.")
            return

        try:
            full_backup = {}
            # Listataan kaikki kokoelmat tietokannasta
            collections = await self.bot.db.list_collection_names()
            
            for coll_name in collections:
                # Muutetaan cursor listaksi (limit 1000 dokumenttia per kokoelma)
                documents = await self.bot.db[coll_name].find({}).to_list(length=1000)
                
                # Muutetaan MongoDB:n tyypit JSON-yhteensopivuutta varten
                for doc in documents:
                    if "_id" in doc:
                        doc["_id"] = str(doc["_id"])
                    # Lisätty tuki datetime-tyypeille, jos niitä löytyy
                    for key, value in doc.items():
                        if isinstance(value, datetime.datetime):
                            doc[key] = value.isoformat()
                            
                full_backup[coll_name] = documents

            # Luodaan JSON-tiedosto muistiin
            json_data = json.dumps(full_backup, indent=4, ensure_ascii=False)
            file_buffer = io.BytesIO(json_data.encode("utf-8"))
            
            # Lähetetään tiedosto omistajalle
            owner = await self.get_owner()
            if owner:
                await owner.send(
                    content=f"📦 **TeräsBot Varmuuskopio** — {datetime.date.today()}\nPilvitietokanta: `terasbot_db`",
                    file=discord.File(file_buffer, filename=f"backup_{datetime.date.today()}.json")
                )
                print(f"✅ Varmuuskopio lähetetty omistajalle: {owner.name}")

        except Exception as e:
            print(f"❌ Virhe varmuuskopioinnissa: {e}")

    @commands.command(name="backup_nyt")
    async def manual_backup(self, ctx):
        """Kehittäjäkomento varmuuskopion ottamiseen heti."""
        owner = await self.get_owner()
        if ctx.author.id != owner.id:
            return await ctx.send("⛔ Vain botin omistaja voi ajaa tämän.", delete_after=5)
        
        await ctx.send("🔄 Luodaan varmuuskopiota pilvestä...")
        # Kutsutaan loop-funktiota suoraan kerran
        await self.backup_loop.__wrapped__(self) 
        await ctx.send("✅ Valmis! Tarkista yksityisviestisi.")

async def setup(bot):
    await bot.add_cog(Varmuuskopio(bot))
