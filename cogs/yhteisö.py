import discord
from discord.ext import commands, tasks
from discord import app_commands
import random
import datetime

# Laajennettu lista päivän kysymyksistä
KYSYMYKSET = [
    "Ananas pizzaan, kyllä vai ei?",
    "Mikä on kaikkien aikojen paras tarinapeli?",
    "Jos saisit yhden supervoiman, mikä se olisi?",
    "Kissat vai koirat?",
    "Mitä peliä odotat eniten tällä hetkellä?",
    "Mikä on paras elokuva tai sarja, jonka olet katsonut lähiaikoina?",
    "Jos sinun pitäisi pelata vain yhtä peliä loppuelämäsi ajan, mikä se olisi?",
    "Mitä tekisit ensimmäisenä, jos voittaisit lotossa?",
    "Mikä on lempiruokasi?",
    "PC vai konsoli? Miksi?",
    "Mikä on ärsyttävin asia videopeleissä?",
    "Mikä on paras energiajuoma tai limppari?",
    "Oletko mieluummin loistava yhdessä pelissä vai keskiverto kaikissa peleissä?",
    "Mikä on ensimmäinen videopeli, jota muistat pelanneesi?",
    "Mikä peli on saanut sinut raivoamaan (rage quit) kaikkein pahiten?",
    "Mikä on paras pelin soundtrack (musiikki) ikinä?",
    "Jos voisit siirtyä asumaan minkä tahansa videopelin maailmaan, minkä valitsisit?",
    "Pelaatko mieluummin yksinpelejä vai moninpelejä?",
    "Mikä on noloin tapa, jolla olet kuollut videopelissä?",
    "Käytätkö koskaan huijauskoodeja (cheats) yksinpeleissä?",
    "Mikä on kaikkien aikojen yliarvostetuin peli?",
    "Mikä on suosikkihahmosi missään videopelissä?",
    "Laitatko leivän päälle ensin juuston vai kinkun?",
    "Mikä on oudoin asia, jota olet koskaan syönyt?",
    "Kahvi vai tee? Vai ei kumpikaan?",
    "Minkä roskaruokaketjun ruoka on parasta?",
    "Jos saisit syödä loppuelämäsi vain kolmea ruokaa, mitkä ne olisivat?",
    "Suklaa vai salmiakki?",
    "Minkä ruoan laittamista vihaat eniten?",
    "Ketsuppi vai sinappi?",
    "Oletko koskaan syönyt yli 5 euron arvoista hampurilaista? Oliko hintansa väärti?",
    "Mikä on paras pikkupurtava (snack) pelatessa?",
    "Kuka on suosikki supersankarisi?",
    "Jos elämästäsi tehtäisiin elokuva, minkä genren elokuva se olisi?",
    "Mikä on maailman paras bändi tai artisti?",
    "Katsotko sarjoja yksi jakso kerrallaan vai koko kauden putkeen (binge)?",
    "Mikä on pelottavin elokuva, jonka olet nähnyt?",
    "Kuka on kaikkien aikojen paras pahis elokuvissa tai peleissä?",
    "Tähtien Sota vai Taru Sormusten Herrasta?",
    "Mitä sarjaa suosittelisit ihan jokaiselle?",
    "Oletko mieluummin aina 10 minuuttia myöhässä vai 20 minuuttia etuajassa?",
    "Jos sinun pitäisi laulaa karaokea pelastaaksesi henkesi, minkä biisin valitsisit?",
    "Oletko aamuvirkku vai yökukkuja?",
    "Mikä on huonoin neuvo, jonka olet koskaan saanut?",
    "Minkä uuden taidon haluaisit oppia yhdessä yössä?",
    "Jos voisit matkustaa ajassa, menisitkö menneisyyteen vai tulevaisuuteen?",
    "Mikä on paras vitsi, jonka tiedät?",
    "Talvi vai kesä?",
    "Jos olisit eläin, mikä eläin olisit?",
    "Minkä turhan tiedon tai faktan muistat aina?",
    "Uskotko avaruusolioihin?",
    "Mikä on lempi emojisi?"
]

# Asetetaan kello 08:00 Suomen aikaa (06:00 UTC)
KYSYMYS_AIKA = datetime.time(hour=6, minute=0, tzinfo=datetime.timezone.utc)

class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Nyt silmukka käynnistyy taustalla, mutta odottaa aina oikeaa kellonaikaa!
        self.kysymys_loop.start()

    def cog_unload(self):
        self.kysymys_loop.cancel()

    # ==========================================
    # 💡 1. EHDOTUSLAATIKKO
    # ==========================================
    @app_commands.command(name="aseta_ehdotuskanava", description="Aseta kanava, jonne yhteisön ehdotukset menevät")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_ehdotuskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"ehdotus_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ehdotukset ohjataan nyt kanavalle {kanava.mention}!", ephemeral=True)

    @app_commands.command(name="ehdota", description="Ehdota jotain uutta yhteisölle tai striimiin!")
    async def ehdota(self, interaction: discord.Interaction, ehdotus: str):
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        if not conf or not conf.get("ehdotus_channel_id"):
            return await interaction.response.send_message("❌ Ylläpito ei ole vielä asettanut ehdotuskanavaa (`/aseta_ehdotuskanava`).", ephemeral=True)

        kanava = interaction.guild.get_channel(conf["ehdotus_channel_id"])
        if not kanava:
            return await interaction.response.send_message("❌ Ehdotuskanavaa ei löytynyt.", ephemeral=True)

        embed = discord.Embed(title="💡 Uusi ehdotus!", description=f"**{ehdotus}**", color=discord.Color.gold())
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url if interaction.user.display_avatar else None)
        embed.set_footer(text="Mitä mieltä olet? Äänestä alta!")

        await interaction.response.send_message("✅ Ehdotuksesi on lähetetty! Kiitos!", ephemeral=True)

        msg = await kanava.send(embed=embed)
        await msg.add_reaction("👍")
        await msg.add_reaction("👎")

    # ==========================================
    # ❓ 2. PÄIVÄN KYSYMYS
    # ==========================================
    @app_commands.command(name="aseta_kysymyskanava", description="Aseta kanava automaattisille päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kysymyskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kysymys_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset ilmestyvät nyt kanavalle {kanava.mention}!", ephemeral=True)

    @app_commands.command(name="kysy_nyt", description="Arvo ja lähetä satunnainen kysymys chattiin TÄLLÄ HETKELLÄ")
    @app_commands.checks.has_permissions(administrator=True)
    async def kysy_nyt(self, interaction: discord.Interaction):
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        if not conf or not conf.get("kysymys_channel_id"):
            return await interaction.response.send_message("❌ Kysymyskanavaa ei ole asetettu (`/aseta_kysymyskanava`).", ephemeral=True)

        kanava = interaction.guild.get_channel(conf["kysymys_channel_id"])
        if not kanava:
            return await interaction.response.send_message("❌ Kysymyskanavaa ei löytynyt.", ephemeral=True)

        kysymys = random.choice(KYSYMYKSET)
        embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{kysymys}**", color=discord.Color.blue())
        
        await kanava.send(embed=embed)
        await interaction.response.send_message("✅ Kysymys lähetetty chattiin!", ephemeral=True)

    # HUOM: Tässä on uusi, kellonaikaan sidottu ajastin! Se korvaa sen vanhan 24h loopin.
    @tasks.loop(time=KYSYMYS_AIKA)
    async def kysymys_loop(self):
        await self.bot.wait_until_ready()
        
        kysymys = random.choice(KYSYMYKSET)
        embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{kysymys}**", color=discord.Color.blue())

        cursor = self.bot.config_col.find({"kysymys_channel_id": {"$exists": True}})
        configs = await cursor.to_list(length=100)
        
        for conf in configs:
            guild_id = conf.get("guild_id")
            channel_id = conf.get("kysymys_channel_id")
            
            guild = self.bot.get_guild(guild_id)
            if guild:
                kanava = guild.get_channel(channel_id)
                if kanava:
                    try:
                        await kanava.send(embed=embed)
                    except discord.Forbidden:
                        pass

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
