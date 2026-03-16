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

    @tasks.loop(hours=24)
    async def backup_loop(self):
        """Luo varmuuskopion kaikista kokoelmista ja lähettää sen omistajalle."""
        await self.bot.wait_until_ready()
        
        if self.bot.db is None:
            print("⚠️ Varmuuskopiointi epäonnistui: Tietokantayhteyttä ei ole.")
            return

        try:
            full_backup = {}
            # Listataan kaikki kokoelmat tietokannasta
            collections = await self.bot.db.list_collection_names()
            
            for coll_name in collections:
                cursor = self.bot.db[coll_name].find({})
                documents = await cursor.to_list(length=1000)
                # Muutetaan MongoDB:n ObjectId merkkijonoksi JSON-yhteensopivuutta varten
                for doc in documents:
                    if "_id" in doc:
                        doc["_id"] = str(doc["_id"])
                full_backup[coll_name] = documents

            # Luodaan JSON-tiedosto muistiin
            json_data = json.dumps(full_backup, indent=4, ensure_ascii=False)
            file_buffer = io.BytesIO(json_data.encode("utf-8"))
            
            # Lähetetään tiedosto omistajalle
            owner = await self.bot.fetch_user(self.bot.get_cog('Admin').owner_id)
            if owner:
                await owner.send(
                    content=f"📦 **TeräsBot Varmuuskopio** — {datetime.date.today()}",
                    file=discord.File(file_buffer, filename=f"backup_{datetime.date.today()}.json")
                )
                print(f"✅ Varmuuskopio lähetetty omistajalle: {owner.name}")

        except Exception as e:
            print(f"❌ Virhe varmuuskopioinnissa: {e}")

    @commands.command(name="backup_nyt")
    async def manual_backup(self, ctx):
        """Kehittäjäkomento varmuuskopion ottamiseen heti."""
        if ctx.author.id != self.bot.get_cog('Admin').owner_id:
            return
        
        await ctx.send("🔄 Luodaan varmuuskopiota...")
        await self.backup_loop()
        await ctx.send("✅ Valmis! Tarkista yksityisviestisi.")

async def setup(bot):
    await bot.add_cog(Varmuuskopio(bot))
