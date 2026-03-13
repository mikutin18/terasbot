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
        self.config_file = "palvelin_asetukset.json"
        self.synttari_tarkistus.start()

    def cog_unload(self):
        self.synttari_tarkistus.cancel()

    # --- DATAN HALLINTA ---
    def lataa_data(self, tiedosto):
        if os.path.exists(tiedosto):
            with open(tiedosto, "r") as f:
                try:
                    return json.load(f)
                except json.JSONDecodeError:
                    return {}
        return {}

    def tallenna_data(self, tiedosto, data):
        with open(tiedosto, "w") as f:
            json.dump(data, f, indent=4)

    # --- KÄYTTÄJIEN KOMENNOT ---
    @app_commands.command(name="synttarit_aseta", description="Aseta syntymäpäiväsi (PP.KK.)")
    async def aseta(self, interaction: discord.Interaction, paiva_kuukausi: str):
        data = self.lataa_data(self.data_file)
        user_id = str(interaction.user.id)
        
        try:
            # Varmistetaan oikea muoto
            datetime.datetime.strptime(paiva_kuukausi, "%d.%m.")
            data[user_id] = paiva_kuukausi
            self.tallenna_data(self.data_file, data)
            await interaction.response.send_message(f"Syntymäpäiväsi ({paiva_kuukausi}) on tallennettu! 🎂", ephemeral=True)
        except ValueError:
            await interaction.response.send_message("❌ Käytä muotoa PP.KK. (esim. 15.05.)", ephemeral=True)

    @app_commands.command(name="synttarit_poista", description="Poista omat syntymäpäivätietosi")
    async def poista(self, interaction: discord.Interaction):
        data = self.lataa_data(self.data_file)
        user_id = str(interaction.user.id)
        
        if user_id in data:
            del data[user_id]
            self.tallenna_data(self.data_file, data)
            await interaction.response.send_message("Syntymäpäiväsi on poistettu botin muistista. 🗑️", ephemeral=True)
        else:
            await interaction.response.send_message("Tietojasi ei löytynyt.", ephemeral=True)

    @app_commands.command(name="synttarit_seuraavat", description="Näyttää listan palvelimen tulevista syntymäpäivistä")
    async def seuraavat(self, interaction: discord.Interaction):
        data = self.lataa_data(self.data_file)
        if not data:
            return await interaction.response.send_message("Kukaan ei ole vielä asettanut syntymäpäiviään. 😢", ephemeral=True)

        tulevat = []
        tanaan = datetime.datetime.now()
        vuosi = tanaan.year

        for user_id, pvm_str in data.items():
            member = interaction.guild.get_member(int(user_id))
            if member:
                try:
                    paiva, kuukausi = map(int, pvm_str.strip(".").split("."))
                    synttari = datetime.datetime(vuosi, kuukausi, paiva)
                    
                    if synttari < tanaan.replace(hour=0, minute=0, second=0, microsecond=0):
                        synttari = datetime.datetime(vuosi + 1, kuukausi, paiva)
                    
                    tulevat.append((member.display_name, synttari, pvm_str))
                except ValueError:
                    continue

        if not tulevat:
            return await interaction.response.send_message("Tämän palvelimen jäseniä ei löytynyt tietokannasta.", ephemeral=True)

        tulevat.sort(key=lambda x: x[1])

        embed = discord.Embed(
            title="🎂 Tulevat syntymäpäivät",
            color=discord.Color.blue(),
            description="Tässä listaus tämän palvelimen seuraavista juhlista!"
        )

        for nimi, _, pvm_muoto in tulevat[:10]:
            embed.add_field(name=nimi, value=pvm_muoto, inline=True)

        await interaction.response.send_message(embed=embed)

    # --- YLLÄPIDON KOMENNOT ---
    @app_commands.command(name="synttarit_kanava", description="Aseta kanava onnitteluille (Vain ylläpitäjät)")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        config = self.lataa_data(self.config_file)
        config[str(interaction.guild.id)] = kanava.id
        self.tallenna_data(self.config_file, config)
        
        await interaction.response.send_message(f"✅ Synttäri-ilmoitukset lähetetään jatkossa kanavalle: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="synttarit_yllapito_poista", description="Poista tietyn käyttäjän tiedot (Vain ylläpitäjät)")
    @app_commands.checks.has_permissions(administrator=True)
    async def admin_poista(self, interaction: discord.Interaction, kayttaja: discord.Member):
        data = self.lataa_data(self.data_file)
        user_id = str(kayttaja.id)
        
        if user_id in data:
            del data[user_id]
            self.tallenna_data(self.data_file, data)
            await interaction.response.send_message(f"Käyttäjän {kayttaja.display_name} tiedot poistettu. 🗑️", ephemeral=True)
        else:
            await interaction.response.send_message(f"Käyttäjän tietoja ei löytynyt.", ephemeral=True)

    @app_commands.command(name="synttarit_ohje", description="Näyttää ohjeet syntymäpäiväkomentojen käyttöön")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🎂 TeräsBot - Syntymäpäiväohje",
            description="Tervetuloa mukaan juhlimaan! Näin käytät komentoja:",
            color=discord.Color.gold()
        )
        embed.add_field(
            name="👤 Käyttäjille",
            value="**/synttarit_aseta [pp.kk.]**\n**/synttarit_poista**\n**/synttarit_seuraavat**",
            inline=False
        )
        embed.add_field(
            name="🛡️ Ylläpidolle",
            value="**/synttarit_kanava [#kanava]**\n**/synttarit_yllapito_poista [@käyttäjä]**",
            inline=False
        )
        embed.set_footer(text="TeräsBot muistaa merkkipäivät puolestasi!")
        await interaction.response.send_message(embed=embed)

    # --- AUTOMAATTINEN TARKISTUS ---
    @tasks.loop(hours=24)
    async def synttari_tarkistus(self):
        await self.bot.wait_until_ready()
        
        nyt = datetime.datetime.now().strftime("%d.%m.")
        synttarit = self.lataa_data(self.data_file)
        asetukset = self.lataa_data(self.config_file)
        
        for guild in self.bot.guilds:
            guild_id = str(guild.id)
            
            if guild_id in asetukset:
                kanava_id = asetukset[guild_id]
                kanava = self.bot.get_channel(kanava_id)
                
                if kanava:
                    for user_id, pvm in synttarit.items():
                        if pvm == nyt:
                            member = guild.get_member(int(user_id))
                            if member:
                                embed = discord.Embed(
                                    title="🎊 HYVÄÄ SYNTYMÄPÄIVÄÄ!",
                                    description=f"Tänään juhlitaan käyttäjää {member.mention}!\nToivottavasti päiväsi on täynnä terästä ja kakkua! 🎂✨",
                                    color=discord.Color.green(),
                                    timestamp=datetime.datetime.now()
                                )
                                embed.set_thumbnail(url="https://cdn.streamelements.com/uploads/01kgsts5zz5vhpcv24ysf7y1sn.webp")
                                embed.set_footer(text="TeräsBot - Synttäriosasto")
                                
                                try:
                                    await kanava.send(content=f"{member.mention}", embed=embed)
                                except:
                                    continue

async def setup(bot):
    await bot.add_cog(Synttarit(bot))
