import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime

class Synttarit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käytetään main.py:ssä alustettua tietokantaa
        self.db = bot.db 
        self.synttari_tarkistus.start()

    def cog_unload(self):
        self.synttari_tarkistus.cancel()

    # --- KÄYTTÄJIEN KOMENNOT ---
    @app_commands.command(name="synttarit_aseta", description="Aseta syntymäpäiväsi (PP.KK.)")
    async def aseta(self, interaction: discord.Interaction, paiva_kuukausi: str):
        try:
            # Validoidaan pvm-muoto
            datetime.datetime.strptime(paiva_kuukausi, "%d.%m.")
            
            # Tallennetaan MongoDB:hen (upsert=True päivittää jos löytyy, luo jos ei)
            await self.db.synttarit.update_one(
                {"user_id": interaction.user.id},
                {"$set": {"pvm": paiva_kuukausi, "username": interaction.user.name}},
                upsert=True
            )
            await interaction.response.send_message(f"Syntymäpäiväsi ({paiva_kuukausi}) on tallennettu! 🎂", ephemeral=True)
        except ValueError:
            await interaction.response.send_message("❌ Käytä muotoa PP.KK. (esim. 15.05.)", ephemeral=True)

    @app_commands.command(name="synttarit_poista", description="Poista omat syntymäpäivätietosi")
    async def poista(self, interaction: discord.Interaction):
        result = await self.db.synttarit.delete_one({"user_id": interaction.user.id})
        
        if result.deleted_count > 0:
            await interaction.response.send_message("Syntymäpäiväsi on poistettu botin muistista. 🗑️", ephemeral=True)
        else:
            await interaction.response.send_message("Tietojasi ei löytynyt.", ephemeral=True)

    @app_commands.command(name="synttarit_seuraavat", description="Näyttää listan palvelimen tulevista syntymäpäivistä")
    async def seuraavat(self, interaction: discord.Interaction):
        # Haetaan kaikki synttärit tietokannasta
        cursor = self.db.synttarit.find({})
        all_data = await cursor.to_list(length=1000)
        
        if not all_data:
            return await interaction.response.send_message("Kukaan ei ole vielä asettanut syntymäpäiviään. 😢", ephemeral=True)

        tulevat = []
        tanaan = datetime.datetime.now()
        vuosi = tanaan.year

        for doc in all_data:
            user_id = doc["user_id"]
            pvm_str = doc["pvm"]
            
            member = interaction.guild.get_member(user_id)
            if member:
                try:
                    paiva, kuukausi = map(int, pvm_str.strip(".").split("."))
                    synttari = datetime.datetime(vuosi, kuukausi, paiva)
                    
                    if synttari < tanaan.replace(hour=0, minute=0, second=0, microsecond=0):
                        synttari = datetime.datetime(vuosi + 1, kuukausi, paiva)
                    
                    tulevat.append((member.display_name, synttari, pvm_str))
                except:
                    continue

        if not tulevat:
            return await interaction.response.send_message("Tämän palvelimen jäseniä ei löytynyt tietokannasta.", ephemeral=True)

        tulevat.sort(key=lambda x: x[1])

        embed = discord.Embed(title="🎂 Tulevat syntymäpäivät", color=discord.Color.blue())
        for nimi, _, pvm_muoto in tulevat[:10]:
            embed.add_field(name=nimi, value=pvm_muoto, inline=True)

        await interaction.response.send_message(embed=embed)

    # --- YLLÄPIDON KOMENNOT ---
    @app_commands.command(name="synttarit_kanava", description="Aseta kanava onnitteluille (Vain ylläpitäjät)")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.db.config.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"synttari_kanava": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Synttäri-ilmoitukset lähetetään kanavalle: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="synttarit_ohje", description="Näyttää ohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🎂 TeräsBot - Ohje", color=discord.Color.gold())
        embed.add_field(name="Käyttäjät", value="`/synttarit_aseta`, `/synttarit_poista`, `/synttarit_seuraavat`", inline=False)
        embed.add_field(name="Ylläpito", value="`/synttarit_kanava`", inline=False)
        await interaction.response.send_message(embed=embed)

    # --- AUTOMAATTINEN TARKISTUS ---
    @tasks.loop(hours=24)
    async def synttari_tarkistus(self):
        await self.bot.wait_until_ready()
        nyt = datetime.datetime.now().strftime("%d.%m.")
        
        # Haetaan kaikki synttärit ja palvelinasetukset
        synttarit = await self.db.synttarit.find({}).to_list(length=None)
        
        for guild in self.bot.guilds:
            config = await self.db.config.find_one({"guild_id": guild.id})
            if config and "synttari_kanava" in config:
                kanava = guild.get_channel(config["synttari_kanava"])
                if kanava:
                    for s in synttarit:
                        if s["pvm"] == nyt:
                            member = guild.get_member(s["user_id"])
                            if member:
                                embed = discord.Embed(
                                    title="🎊 HYVÄÄ SYNTYMÄPÄIVÄÄ!",
                                    description=f"Tänään juhlitaan käyttäjää {member.mention}! 🎂✨",
                                    color=discord.Color.green()
                                )
                                embed.set_thumbnail(url="https://cdn.streamelements.com/uploads/01kgsts5zz5vhpcv24ysf7y1sn.webp")
                                try:
                                    await kanava.send(content=f"{member.mention}", embed=embed)
                                except:
                                    continue

async def setup(bot):
    await bot.add_cog(Synttarit(bot))
