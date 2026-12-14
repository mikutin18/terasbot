import discord
from discord.ext import commands, tasks
import json
import io
import datetime
from datetime import time

class Varmuuskopio(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.backup_loop.start()

    def cog_unload(self):
        self.backup_loop.cancel()

    @tasks.loop(time=time(hour=20, minute=0, second=0))
    async def backup_loop(self):
        await self.bot.wait_until_ready()
        
        if self.bot.db is None:
            print("❌ Varmuuskopiointi epäonnistui: Tietokantayhteyttä ei ole.")
            return

        try:
            full_backup = {}
            collections = await self.bot.db.list_collection_names()
            
            for coll_name in collections:
                cursor = self.bot.db[coll_name].find({})
                documents = await cursor.to_list(length=1000)
                for doc in documents:
                    if "_id" in doc:
                        doc["_id"] = str(doc["_id"])
                    if "guild_id" in doc:
                        doc["guild_id"] = str(doc["guild_id"])
                full_backup[coll_name] = documents

            json_data = json.dumps(full_backup, indent=4, ensure_ascii=False)
            file_buffer = io.BytesIO(json_data.encode("utf-8"))
            
            app_info = await self.bot.application_info()
            kehittaja = app_info.team.owner if app_info.team else app_info.owner
            
            if kehittaja:
                await kehittaja.send(
                    content=f"📦 **TeräsBot Varmuuskopio** — {datetime.date.today()}",
                    file=discord.File(file_buffer, filename=f"backup_{datetime.date.today()}.json")
                )
                print(f"✅ Varmuuskopio lähetetty omistajalle: {kehittaja.name}")

        except Exception as e:
            print(f"❌ Virhe varmuuskopioinnissa: {e}")

    @commands.command(name="backup_nyt")
    async def manual_backup(self, ctx):
        app_info = await self.bot.application_info()
        owner_id = app_info.team.owner.id if app_info.team else app_info.owner.id
        
        if ctx.author.id != owner_id:
            return
        
        await ctx.send("⏳ Luodaan varmuuskopiota...")
        await self.backup_loop()
        await ctx.send("✅ Valmis! Tarkista yksityisviestisi.")

async def setup(bot):
    await bot.add_cog(Varmuuskopio(bot))