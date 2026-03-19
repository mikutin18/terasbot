import discord
from discord.ext import commands, tasks
import json
import io
import datetime

class Varmuuskopio(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käynnistetään automaattinen looppi
        self.backup_loop.start()

    def cog_unload(self):
        self.backup_loop.cancel()

    @tasks.loop(hours=24)
    async def backup_loop(self):
        """Luo varmuuskopion käyttämällä botin valmista pilviyhteyttä."""
        await self.bot.wait_until_ready()
        
        # Odotetaan, että main.py on ehtinyt luoda db-yhteyden
        if not hasattr(self.bot, "db") or self.bot.db is None:
            return

        try:
            full_backup = {}
            # Käytetään botin olemassa olevaa db-oliota (ei localhostia!)
            collections = await self.bot.db.list_collection_names()
            
            for coll_name in collections:
                cursor = self.bot.db[coll_name].find({})
                documents = await cursor.to_list(length=5000)
                
                cleaned_docs = []
                for doc in documents:
                    # Muutetaan MongoDB:n erikoistyypit JSON-ystävällisiksi
                    if "_id" in doc:
                        doc["_id"] = str(doc["_id"])
                    
                    for key, value in doc.items():
                        if isinstance(value, datetime.datetime):
                            doc[key] = value.isoformat()
                            
                    cleaned_docs.append(doc)
                
                full_backup[coll_name] = cleaned_docs

            # Luodaan JSON-tiedosto
            json_data = json.dumps(full_backup, indent=4, ensure_ascii=False)
            file_buffer = io.BytesIO(json_data.encode("utf-8"))
            file_buffer.seek(0)
            
            # Haetaan botin omistaja automaattisesti
            app = await self.bot.application_info()
            owner = app.owner
            
            if owner:
                current_date = datetime.date.today().strftime('%d.%m.%Y')
                await owner.send(
                    content=f"📦 **TeräsBot Varmuuskopio** — {current_date}\nKaikki tietokannan tiedot on varmuuskopioitu JSON-muotoon.",
                    file=discord.File(file_buffer, filename=f"terasbot_backup_{datetime.date.today()}.json")
                )
                print(f"✅ Automaattinen varmuuskopio lähetetty omistajalle: {owner.name}")

        except Exception as e:
            print(f"❌ Virhe varmuuskopioinnissa: {e}")

    @commands.command(name="backup_nyt")
    async def manual_backup(self, ctx):
        """Pikakomento varmuuskopion ottamiseen heti (vain omistajalle)."""
        app = await self.bot.application_info()
        if ctx.author.id != app.owner.id:
            return await ctx.send("❌ Vain botin kehittäjä voi suorittaa tämän.")
        
        await ctx.send("🔄 Luodaan varmuuskopiota tietokannasta...")
        await self.backup_loop()
        await ctx.send("✅ Varmuuskopio lähetetty yksityisviestilläsi!")

async def setup(bot):
    await bot.add_cog(Varmuuskopio(bot))
