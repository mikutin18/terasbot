import discord
from discord.ext import commands, tasks
import json
import io
import datetime
import asyncio

class Varmuuskopio(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.backup_loop.start()

    def cog_unload(self):
        self.backup_loop.cancel()

    async def get_owner(self):
        """Hakee botin omistajan dynaamisesti."""
        if not hasattr(self.bot, 'owner_id') or self.bot.owner_id is None:
            try:
                app_info = await self.bot.application_info()
                self.bot.owner_id = app_info.owner.id
            except Exception as e:
                print(f"❌ Omistajan haku epäonnistui: {e}")
                return None
        return await self.bot.fetch_user(self.bot.owner_id)

    @tasks.loop(hours=24)
    async def backup_loop(self):
        """Luo varmuuskopion kaikista kokoelmista ja lähettää sen omistajalle."""
        await self.bot.wait_until_ready()
        
        # --- SUOJAVIIVE ---
        # Jos tämä on botin käynnistyksen jälkeinen ensimmäinen ajo, 
        # odotetaan minuutti, jotta vältytään spämmi-viesteiltä koodia muokatessa.
        if self.backup_loop.current_loop == 0:
            await asyncio.sleep(60)

        if not hasattr(self.bot, 'db') or self.bot.db is None:
            print("⚠️ Varmuuskopiointi epäonnistui: Tietokantayhteyttä ei ole.")
            return

        try:
            full_backup = {}
            # Listataan kaikki kokoelmat tietokannasta
            collections = await self.bot.db.list_collection_names()
            
            for coll_name in collections:
                # Muutetaan cursor listaksi
                documents = await self.bot.db[coll_name].find({}).to_list(length=2000)
                
                # Muutetaan MongoDB:n tyypit JSON-yhteensopivuutta varten
                for doc in documents:
                    if "_id" in doc:
                        doc["_id"] = str(doc["_id"])
                    
                    # Tarkistetaan ja muutetaan kaikki datetime-objektit tekstiksi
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
                    content=(
                        f"📦 **TeräsBot Varmuuskopio Automaatio**\n"
                        f"📅 Päivämäärä: `{datetime.date.today()}`\n"
                        f"🗄️ Tietokanta: `terasbot_db`"
                    ),
                    file=discord.File(file_buffer, filename=f"terasbot_backup_{datetime.date.today()}.json")
                )
                print(f"✅ Automaattinen varmuuskopio lähetetty omistajalle: {owner.name}")

        except Exception as e:
            print(f"❌ Virhe varmuuskopioinnissa: {e}")

    @commands.command(name="backup_nyt")
    async def manual_backup(self, ctx):
        """Kehittäjäkomento varmuuskopion ottamiseen heti."""
        owner = await self.get_owner()
        if not owner or ctx.author.id != owner.id:
            return await ctx.send("⛔ Vain botin omistaja voi ajaa tämän.", delete_after=5)
        
        await ctx.send("🔄 Luodaan varmuuskopiota pilvitietokannasta... Odota hetki.")
        
        # Pakotetaan varmuuskopiointi ajoon välittömästi ilman loopin odotusta
        # (Käytetään sisäistä logiikkaa mutta ohitetaan loopin aikataulu)
        try:
            # Tässä kohdassa ajetaan kopiointi-logiikka uudelleen tai kutsutaan loopin rungon funktiota
            # Mutta yksinkertaisuuden vuoksi kopioimme logiikan tähän tai kutsumme loopia:
            await self.backup_loop.__wrapped__(self)
            await ctx.send("✅ Varmuuskopio lähetetty yksityisviestillä!")
        except Exception as e:
            await ctx.send(f"❌ Manuaalinen varmuuskopio epäonnistui: {e}")

async def setup(bot):
    await bot.add_cog(Varmuuskopio(bot))
