import discord
from discord.ext import commands, tasks
from discord import app_commands
import json
import io
import datetime

class Varmuuskopio(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käynnistetään automaattinen silmukka
        self.backup_loop.start()

    def cog_unload(self):
        self.backup_loop.cancel()

    @tasks.loop(hours=24)
    async def backup_loop(self):
        """Luo varmuuskopion automaattisesti taustalla."""
        await self.bot.wait_until_ready()
        
        if not hasattr(self.bot, "db") or self.bot.db is None:
            return

        # Kutsutaan varsinaista varmuuskopiointilogiikkaa
        await self.suorita_varmuuskopiointi()

    async def suorita_varmuuskopiointi(self, kohde=None):
        """Varsinainen logiikka joka hakee datan ja lähettää sen."""
        try:
            full_backup = {}
            collections = await self.bot.db.list_collection_names()
            
            for coll_name in collections:
                cursor = self.bot.db[coll_name].find({})
                documents = await cursor.to_list(length=5000)
                
                cleaned_docs = []
                for doc in documents:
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
            
            pvm = datetime.date.today().strftime('%d.%m.%Y')
            tiedostonimi = f"terasbot_backup_{datetime.date.today()}.json"
            tiedosto = discord.File(file_buffer, filename=tiedostonimi)

            # Jos kohdetta ei ole määritelty, lähetetään omistajalle
            if kohde is None:
                app = await self.bot.application_info()
                kohde = app.owner

            if kohde:
                await kohde.send(
                    content=f"📦 **TeräsBot Varmuuskopio** — {pvm}",
                    file=tiedosto
                )
                print(f"✅ Varmuuskopio lähetetty: {kohde.name}")
                return True

        except Exception as e:
            print(f"❌ Virhe varmuuskopioinnissa: {e}")
            return False

    # TÄMÄ ON NYT SLASH-KOMENTO
    @app_commands.command(name="backup_nyt", description="Luo ja lähettää varmuuskopion tietokannasta heti")
    async def manual_backup(self, interaction: discord.Interaction):
        """Pikakomento varmuuskopion ottamiseen heti."""
        app = await self.bot.application_info()
        
        # Vain botin omistaja saa suorittaa tämän
        if interaction.user.id != app.owner.id:
            return await interaction.response.send_message("❌ Vain botin kehittäjä voi suorittaa tämän toiminnon.", ephemeral=True)
        
        await interaction.response.send_message("🔄 Luodaan varmuuskopiota pilvitietokannasta...", ephemeral=True)
        
        onnistui = await self.suorita_varmuuskopiointi(kohde=interaction.user)
        
        if onnistui:
            await interaction.followup.send("✅ Valmis! Varmuuskopio on lähetetty yksityisviestilläsi.", ephemeral=True)
        else:
            await interaction.followup.send("❌ Varmuuskopiointi epäonnistui. Tarkista lokit.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Varmuuskopio(bot))
