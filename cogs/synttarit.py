import discord
from discord import app_commands
from discord.ext import commands, tasks
import json
import os
import datetime

class Synttarit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = "synttari_data.json"
        self.synttari_tarkistus.start()

    def cog_unload(self):
        self.synttari_tarkistus.cancel()

    def lataa_data(self):
        if os.path.exists(self.data_file):
            with open(self.data_file, "r") as f:
                return json.load(f)
        return {}

    def tallenna_data(self, data):
        with open(self.data_file, "w") as f:
            json.dump(data, f, indent=4)

    @app_commands.command(name="synttarit_aseta", description="Aseta syntymäpäiväsi (PP.KK.)")
    async def aseta(self, interaction: discord.Interaction, paiva_kuukausi: str):
        data = self.lataa_data()
        user_id = str(interaction.user.id)
        
        try:
            # Varmistetaan että muoto on oikea
            datetime.datetime.strptime(paiva_kuukausi, "%d.%m.")
            data[user_id] = paiva_kuukausi
            self.tallenna_data(data)
            await interaction.response.send_message(f"Syntymäpäiväsi ({paiva_kuukausi}) on tallennettu! 🎂", ephemeral=True)
        except ValueError:
            await interaction.response.send_message("❌ Käytä muotoa PP.KK. (esim. 15.05.)", ephemeral=True)

    @app_commands.command(name="synttarit_poista", description="Poista omat syntymäpäivä tietosi")
    async def poista(self, interaction: discord.Interaction):
        data = self.lataa_data()
        user_id = str(interaction.user.id)
        
        if user_id in data:
            del data[user_id]
            self.tallenna_data(data)
            await interaction.response.send_message("Syntymäpäiväsi on poistettu botin muistista. 🗑️", ephemeral=True)
        else:
            await interaction.response.send_message("Tietojasi ei löytynyt tietokannasta.", ephemeral=True)

    @app_commands.command(name="synttarit_lista", description="Listaa kaikki asetetut syntymäpäivät")
    async def lista(self, interaction: discord.Interaction):
        data = self.lataa_data()
        if not data:
            return await interaction.response.send_message("Kukaan ei ole vielä asettanut syntymäpäiviään. 😢")

        lista_teksti = "🎂 **Yhteisön syntymäpäivät:**\n"
        for user_id, pvm in sorted(data.items(), key=lambda x: x[1]):
            lista_teksti += f"• <@{user_id}>: {pvm}\n"
        
        await interaction.response.send_message(lista_teksti)

    @tasks.loop(hours=24)
    async def synttari_tarkistus(self):
        await self.bot.wait_until_ready()
        
        nyt = datetime.datetime.now().strftime("%d.%m.")
        data = self.lataa_data()
        
        # --- VAIHDA TÄHÄN KANAVAN ID ---
        ILMOITUS_KANAVA_ID = 123456789012345678 
        
        kanava = self.bot.get_channel(ILMOITUS_KANAVA_ID)
        if kanava:
            for user_id, pvm in data.items():
                if pvm == nyt:
                    # Luodaan hieno onnittelukortti
                    embed = discord.Embed(
                        title="🎊 HYVÄÄ SYNTYMÄPÄIVÄÄ!",
                        description=f"Tänään juhlitaan käyttäjää <@{user_id}>!\nToivottavasti päiväsi on täynnä terästä ja kakkua! 🎂✨",
                        color=discord.Color.green(),
                        timestamp=datetime.datetime.now()
                    )
                    embed.set_thumbnail(url="https://cdn.streamelements.com/uploads/01kgsts5zz5vhpcv24ysf7y1sn.webp")
                    embed.set_footer(text="TeräsBot - Synttäriosasto")
                    
                    await kanava.send(content=f"<@{user_id}>", embed=embed)

async def setup(bot):
    await bot.add_cog(Synttarit(bot))
