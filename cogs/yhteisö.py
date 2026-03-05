import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import random

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käynnistetään automaattinen silmukka heti
        self.paivan_kysymys_looppi.start()

    def cog_unload(self):
        self.paivan_kysymys_looppi.cancel()

    # Määritetään kellonaika (klo 10:00 UTC on n. klo 12:00 Suomen aikaa)
    aika = datetime.time(hour=10, minute=0)

    @tasks.loop(time=aika)
    async def paivan_kysymys_looppi(self):
        # HUOM: Varmista että palvelimesi ID on oikein alla
        # Tai haetaan se botin asetuksista
        guild_id = 123456789012345678  # VAIHDA TÄHÄN OMA PALVELIN ID
        config = await self.bot.config_col.find_one({"guild_id": guild_id})
        
        if config and "suggest_channel_id" in config:
            channel = self.bot.get_channel(int(config["suggest_channel_id"]))
            if channel:
                kysymykset = [
                    "Kuuluuko ananas pizzaan?",
                    "Mikä on paras peli, jota kukaan muu ei tunnu tuntevan?",
                    "Mikä on paras energiajuoma?",
                    "PC vai Konsoli?",
                    "Mikä on paras muisto tältä palvelimelta?",
                    "Jos voisit syödä vain yhtä ruokaa loppuelämäsi, mitä se olisi?",
                    "Mikä on peli, jota olet pelannut eniten tunteja?",
                    "Mikä on paras elokuva, jonka olet katsonut viime aikoina?",
                    "Oletko aamuvirkku vai yökukkuja?",
                    "Jos voittaisit miljoonan, mikä olisi ensimmäinen asia jonka ostaisit?",
                    "Kissa vai koira?",
                    "Mikä on unelmiesi matkakohde?",
                    "Pitäisikö ketsuppia säilyttää kaapissa vai jääkaapissa?",
                    "Mikä on suosikkisi ulkoilma-aktiviteeteista?",
                    "Jos saisit liput mihin tahansa konserttiin, kenen keikalle menisit?",
                    "Mikä on viimeisin kirja, jonka olet lukenut?",
                    "Pidätkö enemmän elokuvateatterista vai kotisohvasta?",
                    "Mikä on paras lautapeli illanviettoon?",
                    "Osaatko soittaa jotain instrumenttia?",
                    "Mitä podcasteja kuuntelet mieluiten?",
                    "Mitä harrastusta suosittelisit muillekin?",
                    "Mikä on paras tapa aloittaa lauantai-aamu?",
                    "Mikä on oudoin ruokayhdistelmä, josta pidät?",
                    "Mikä on paras vuodenaika ja miksi?"
                ]
                
                valittu_kysymys = random.choice(kysymykset)

                embed = discord.Embed(
                    title="❓ Päivän Kysymys!",
                    description=f"**{valittu_kysymys}**",
                    color=0x2d55ff
                )
                
                nykyinen_pvm = discord.utils.utcnow().strftime("%-d.%-m.%Y")
                embed.set_footer(text=f"{nykyinen_pvm} 12.00")

                viesti = await channel.send(embed=embed)
                await viesti.add_reaction("✅")
                await viesti.add_reaction("❌")

    @app_commands.command(name="kysy_nyt", description="❓ Lähetä päivän kysymys heti kanavalle")
    @app_commands.checks.has_permissions(administrator=True)
    async def kysy_nyt(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(
            title="❓ Päivän Kysymys!",
            description=f"**{kysymys}**",
            color=0x2d55ff
        )
        
        # Käytetään nykyistä aikaa manuaalisessa kysymyksessä
        aika_nyt = discord.utils.utcnow().strftime("%-d.%-m.%Y %H.%M")
        embed.set_footer(text=f"{aika_nyt}")

        await interaction.response.send_message("✅ Kysymys lähetetty!", ephemeral=True)
        viesti = await interaction.channel.send(embed=embed)
        await viesti.add_reaction("✅")
        await viesti.add_reaction("❌")

    # Muut yhteisö-komennot (tiketit, ehdotukset jne.) pidetään tässä alla...

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
