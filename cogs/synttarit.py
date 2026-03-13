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
            await interaction.response.send_message("Käytä muotoa PP.KK. (esim. 15.05.)", ephemeral=True)

    @app_commands.command(name="synttarit_milloin", description="Tarkista käyttäjän syntymäpäivä")
    async def milloin(self, interaction: discord.Interaction, kayttaja: discord.Member):
        data = self.lataa_data()
        user_id = str(kayttaja.id)
        
        if user_id in data:
            await interaction.response.send_message(f"Käyttäjän **{kayttaja.display_name}** synttärit ovat {data[user_id]}. 🎈")
        else:
            await interaction.response.send_message("Tämä käyttäjä ei ole asettanut syntymäpäiväänsä.")

    @tasks.loop(hours=24)
    async def synttari_tarkistus(self):
        # Odota että botti on valmis
        await self.bot.wait_until_ready()
        
        nyt = datetime.datetime.now().strftime("%d.%m.")
        data = self.lataa_data()
        
        # --- VAIHDA TÄHÄN KANAVAN ID MINNE ONNITTELUT TULEVAT ---
        ILMOITUS_KANAVA_ID = 123456789012345678 
        
        kanava = self.bot.get_channel(ILMOITUS_KANAVA_ID)
        if kanava:
            for user_id, pvm in data.items():
                if pvm == nyt:
                    await kanava.send(f"🎊 **HYVÄÄ SYNTYMÄPÄIVÄÄ** <@{user_id}>! Toivottavasti päiväsi on täynnä terästä! 🎂✨")

async def setup(bot):
    await bot.add_cog(Synttarit(bot))
