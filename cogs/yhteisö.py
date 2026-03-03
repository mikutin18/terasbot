import discord
from discord.ext import commands, tasks
from discord import app_commands
import random
import datetime
import asyncio
import logging

logger = logging.getLogger('terasbot')

# 📝 VALTAVA KYSYMYSPATTERISTO
KYSYMYKSET = [
    "Ananas pizzaan, kyllä vai ei?", "Mikä on kaikkien aikojen paras tarinapeli?",
    "Jos saisit yhden supervoiman, mikä se olisi?", "Mitä peliä odotat eniten tällä hetkellä?",
    "Laitatko leivän päälle ensin juuston vai kinkun?", "Mikä on oudoin asia, jota olet syönyt?",
    "Kahvi vai tee? Vai ei kumpikaan?", "Minkä roskaruokaketjun ruoka on parasta?",
    "Oletko aamuvirkku vai yökukkuja?", "Menneisyys vai tulevaisuus (aikamatka)?",
    "Uskotko avaruusolioihin?", "Lentäminen vai näkymättömyys?"
]

# Asetetaan kello 08:00 Suomen aikaa (UTC+2 talvella)
KYSYMYS_AIKA = datetime.time(hour=6, minute=0, tzinfo=datetime.timezone.utc)

class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.kysymys_loop.start()

    def cog_unload(self):
        self.kysymys_loop.cancel()

    # --- 💡 EHDOTUSLAATIKKO ---
    @app_commands.command(name="aseta_ehdotuskanava", description="Määritä kanava ehdotuksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_ehdotuskanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"ehdotus_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ehdotukset ohjattu kanavalle {kanava.mention}!", ephemeral=True)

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
            timestamp=discord.utils.utcnow()
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url if interaction.user.display_avatar else None)
        embed.set_footer(text="Mitä mieltä olet? Äänestä alta!")

        await interaction.response.send_message("✅ Ehdotus lähetetty!", ephemeral=True)
        msg = await kanava.send(embed=embed)
        await msg.add_reaction("👍")
        await msg.add_reaction("👎")

    # --- ❓ PÄIVÄN KYSYMYS ---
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
        cursor = self.bot.config_col.find({"kysymys_channel_id": {"$exists": True}})
        configs = await cursor.to_list(length=1000)
        
        if not configs:
            return

        kysymys = random.choice(KYSYMYKSET)
        embed = discord.Embed(
            title="❓ Päivän Kysymys!", 
            description=f"**{kysymys}**", 
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )

        for conf in configs:
            try:
                guild_id = int(conf.get("guild_id"))
                guild = self.bot.get_guild(guild_id)
                
                if guild:
                    kanava_id = conf.get("kysymys_channel_id")
                    kanava = guild.get_channel(kanava_id)
                    if kanava:
                        await kanava.send(embed=embed)
            except Exception as e:
                logger.error(f"Virhe lähetettäessä päivän kysymystä: {e}")

    @kysymys_loop.before_loop
    async def before_kysymys_loop(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
