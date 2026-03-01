import discord
from discord.ext import commands, tasks
from discord import app_commands
import random
import datetime
import asyncio
import logging

logger = logging.getLogger('terasbot')

# ==========================================
# 📝 VALTAVA KYSYMYSPATTERISTO (100+ KPL)
# ==========================================
KYSYMYKSET = [
    # --- Pelit & Striimaus ---
    "Ananas pizzaan, kyllä vai ei?", "Mikä on kaikkien aikojen paras tarinapeli?",
    "Jos saisit yhden supervoiman, mikä se olisi?", "Mitä peliä odotat eniten tällä hetkellä?",
    "Jos sinun pitäisi pelata vain yhtä peliä loppuelämäsi ajan, mikä se olisi?",
    "PC vai konsoli? Miksi?", "Mikä on ärsyttävin asia videopeleissä?",
    "Oletko mieluummin loistava yhdessä pelissä vai keskiverto kaikissa peleissä?",
    "Mikä on ensimmäinen videopeli, jota muistat pelanneesi?",
    "Mikä peli on saanut sinut raivoamaan (rage quit) kaikkein pahiten?",
    "Mikä on paras pelin soundtrack ikinä?", "Jos voisit asua missä tahansa pelimaailmassa, minkä valitsisit?",
    "Pelaatko mieluummin yksinpelejä vai moninpelejä?", "Mikä on noloin tapa, jolla olet kuollut videopelissä?",
    "Mikä on kaikkien aikojen yliarvostetuin peli?", "Kuka on suosikkihahmosi missään videopelissä?",
    "Mikä on paras 'paha hahmo' peleissä?", "Mikä peli ansaitsee jatko-osan, jota ei ole vielä tehty?",
    "Pelaatko mieluummin ohjaimella vai hiirellä ja näppäimistöllä?", "Mikä on suosikki peligenresi?",
    "Oletko koskaan itkenyt pelin takia?", "Mikä on paras peli, jota kukaan muu ei tunnu tuntevan?",
    "Mikä on suosikkikarttasi (map) missä tahansa pelissä?", "Jos voisit poistaa yhden pelin maailmasta, mikä se olisi?",
    "Mikä on paras pelikonsoli kautta aikojen?", "Mikä on paras peli-remake?",

    # --- Ruoka & Juoma ---
    "Laitatko leivän päälle ensin juuston vai kinkun?", "Mikä on oudoin asia, jota olet syönyt?",
    "Kahvi vai tee? Vai ei kumpikaan?", "Minkä roskaruokaketjun ruoka on parasta?",
    "Jos saisit syödä loppuelämäsi vain kolmea ruokaa, mitkä ne olisivat?",
    "Suklaa vai salmiakki?", "Minkä ruoan laittamista vihaat eniten?",
    "Ketsuppi vai sinappi?", "Mikä on paras pikkupurtava (snack) pelatessa?",
    "Mikä on paras energiajuoma tai limppari?", "Coca-Cola vai Pepsi?",
    "Mikä on paras jäätelömaku?", "Sipsit vai karkit?", "Voisitko elää ilman karkkia vuoden ajan?",
    "Mikä on lempiruokasi, jota voisit syödä joka päivä?", "Mikä on pahin ruoka, jota olet maistanut?",
    "Oletko enemmän suolaisen vai makean ystävä?", "Taco vai tortilla?", "Mikä on paras dippi sipseille?",

    # --- Viihde & Kulttuuri ---
    "Kuka on suosikki supersankarisi?", "Jos elämästäsi tehtäisiin elokuva, mikä genre se olisi?",
    "Mikä on maailman paras bändi tai artisti?", "Binge-katsotko sarjat vai jakso kerrallaan?",
    "Mikä on pelottavin elokuva, jonka olet nähnyt?", "Kuka on paras pahis elokuvissa?",
    "Tähtien Sota vai Taru Sormusten Herrasta?", "Mitä sarjaa suosittelisit ihan jokaiselle?",
    "Mikä on paras animaatiosarja?", "Mikä on suosikki YouTubettajasi?",
    "Mikä on paras komediaelokuva ikinä?", "Mikä on suosikki anime-sarjasi?",
    "Mikä on paras kirja, jonka olet lukenut?", "Jos voisit tavata minkä tahansa julkkiksen, kuka se olisi?",

    # --- Elämä & Olisitko mieluummin ---
    "Oletko aina 10min myöhässä vai 20min etuajassa?", "Mikä karaoke-biisi pelastaisi henkesi?",
    "Oletko aamuvirkku vai yökukkuja?", "Mikä on huonoin neuvo, jonka olet saanut?",
    "Minkä taidon haluaisit oppia yhdessä yössä?", "Menneisyys vai tulevaisuus (aikamatka)?",
    "Mikä on paras vitsi, jonka tiedät?", "Talvi vai kesä?", "Jos olisit eläin, mikä olisit?",
    "Uskotko avaruusolioihin?", "Mikä on lempi emojisi?", "Mikä on unelma-ammattisi?",
    "Jos löytäisit 100€ maasta, mitä ostaisit?", "Mikä on suosikkivuodenaikasi?",
    "Maailman paras pelaaja ilman katsojia vai huonoin pelaaja 10k katsojalla?",
    "Mikä on suosikkivärisi?", "Minkä eläimen kanssa puhuisit ensin?",
    "Mitä tekisit ensimmäisenä zombiapokalypsissa?", "Mikä on suosikkikohteesi ulkomailla?",
    "Lentäminen vai näkymättömyys?", "Mikä kieli olisi siistiä osata heti?",
    "Mitä harrastat pelien ulkopuolella?", "Viikko ilman nettiä vai viikko ilman suihkua?",
    "Mikä on paras tapa rentoutua?", "Mikä on suosikki juhlapyhäsi?",
    "Minkä ikäisenä haluaisit elää ikuisesti?", "Mikä on suosikki lautapelisi?",
    "Mikä on paras keksintö ikinä?", "Mitä tavaraa ilman et voisi elää päivääkään?",
    "Mikä on suosikkiautosi?", "Matka kuuhun vai matka valtameren pohjaan?",
    "Mikä on pelottavin asia, joka sinulle on tapahtunut?", "Minkä historian tapahtuvan haluaisit nähdä?",
    "Mikä on suosikki urheilulajisi?", "Mikä on paras tapa aloittaa viikonloppu?",
    "Jos saisit nimetä uuden planeetan, mikä sen nimi olisi?", "Mikä on kodin paras huone?"
]

# Asetetaan kello 08:00 Suomen aikaa (06:00 UTC)
KYSYMYS_AIKA = datetime.time(hour=6, minute=0, tzinfo=datetime.timezone.utc)

class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.kysymys_loop.start()

    def cog_unload(self):
        self.kysymys_loop.cancel()

    # ==========================================
    # 💡 1. EHDOTUSLAATIKKO
    # ==========================================
    @app_commands.command(name="aseta_ehdotuskanava", description="Määritä kanava ehdotuksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_ehdotuskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"ehdotus_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ehdotukset ohjataan kanavalle {kanava.mention}!", ephemeral=True)

    @app_commands.command(name="ehdota", description="Lähetä ehdotus yhteisölle")
    async def ehdota(self, interaction: discord.Interaction, ehdotus: str):
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        if not conf or not conf.get("ehdotus_channel_id"):
            return await interaction.response.send_message("❌ Ehdotuskanavaa ei ole asetettu!", ephemeral=True)

        kanava = interaction.guild.get_channel(conf["ehdotus_channel_id"])
        if not kanava:
            return await interaction.response.send_message("❌ Ehdotuskanavaa ei löydy.", ephemeral=True)

        embed = discord.Embed(
            title="💡 Uusi ehdotus!",
            description=f"**{ehdotus}**",
            color=discord.Color.gold(),
            timestamp=datetime.datetime.now()
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url if interaction.user.display_avatar else None)
        embed.set_footer(text="Mitä mieltä olet? Äänestä alta!")

        await interaction.response.send_message("✅ Ehdotus lähetetty!", ephemeral=True)
        msg = await kanava.send(embed=embed)
        await msg.add_reaction("👍")
        await msg.add_reaction("👎")

    # ==========================================
    # ❓ 2. PÄIVÄN KYSYMYS
    # ==========================================
    @app_commands.command(name="aseta_kysymyskanava", description="Määritä kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kysymyskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kysymys_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset ilmestyvät kanavalle {kanava.mention}!", ephemeral=True)

    @app_commands.command(name="kysy_nyt", description="Lähetä satunnainen kysymys heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def kysy_nyt(self, interaction: discord.Interaction):
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        if not conf or not conf.get("kysymys_channel_id"):
            return await interaction.response.send_message("❌ Kanavaa ei ole asetettu!", ephemeral=True)

        kanava = interaction.guild.get_channel(conf["kysymys_channel_id"])
        if kanava:
            kysymys = random.choice(KYSYMYKSET)
            embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{kysymys}**", color=discord.Color.blue())
            await kanava.send(embed=embed)
            await interaction.response.send_message("✅ Kysymys lähetetty!", ephemeral=True)

    @tasks.loop(time=KYSYMYS_AIKA)
    async def kysymys_loop(self):
        await self.bot.wait_until_ready()
        
        # Haetaan kaikki killat, joilla on kanava asetettuna
        cursor = self.bot.config_col.find({"kysymys_channel_id": {"$exists": True}})
        configs = await cursor.to_list(length=1000)
        
        if not configs:
            return

        # Arvotaan yksi yhteinen kysymys kaikille palvelimille
        kysymys = random.choice(KYSYMYKSET)
        embed = discord.Embed(
            title="❓ Päivän Kysymys!", 
            description=f"**{kysymys}**", 
            color=discord.Color.blue(),
            timestamp=datetime.datetime.now()
        )

        for conf in configs:
            guild = self.bot.get_guild(conf.get("guild_id"))
            if guild:
                kanava = guild.get_channel(conf.get("kysymys_channel_id"))
                if kanava:
                    try:
                        await kanava.send(embed=embed)
                        await asyncio.sleep(0.5) # Pieni viive suuria palvelinmääriä varten
                    except Exception as e:
                        logger.error(f"Virhe lähetettäessä kysymystä kiltaan {guild.id}: {e}")

    @kysymys_loop.before_loop
    async def before_kysymys_loop(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
