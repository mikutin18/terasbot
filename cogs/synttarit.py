# -*- coding: utf-8 -*-
import datetime
import discord
from discord import app_commands
from discord.ext import commands, tasks
import pytz  # type: ignore


class Synttarit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.helsinki_tz = pytz.timezone("Europe/Helsinki")
        self.tarkistus_loop.start()

    def cog_unload(self):
        self.tarkistus_loop.cancel()

    async def suorita_tarkistus(self):
        now = datetime.datetime.now(self.helsinki_tz)
        tanaan_paiva = now.strftime("%d.%m.")

        if not hasattr(self.bot, "config_col") or not hasattr(self.bot, "db"):
            return 0

        lahetetyt = 0
        # Käydään läpi kaikki palvelimet, joille on asetettu synttärikanava
        async for config in self.bot.config_col.find({"synttari_kanava": {"$exists": True}}):
            guild = self.bot.get_guild(int(config["guild_id"]))
            if not guild:
                continue

            kanava = guild.get_channel(int(config["synttari_kanava"]))
            if not kanava:
                continue

            # Etsitään tämän päivän synttärisankarit
            async for sankari in self.bot.db.synttarit.find({"pvm": tanaan_paiva}):
                user_id = int(sankari["user_id"])
                jasen = guild.get_member(user_id)

                if not jasen:
                    try:
                        jasen = await guild.fetch_member(user_id)
                    except Exception:
                        jasen = None

                if jasen:
                    await kanava.send(f"🎉 Hyvää syntymäpäivää {jasen.mention}! 🎂")
                    lahetetyt += 1
        return lahetetyt

    @tasks.loop(time=datetime.time(hour=9, minute=0, tzinfo=pytz.timezone("Europe/Helsinki")))
    async def tarkistus_loop(self):
        await self.bot.wait_until_ready()
        await self.suorita_tarkistus()

    @app_commands.command(name="synttarit_aseta", description="Aseta syntymäpäiväsi (PP.KK.)")
    async def aseta(self, it: discord.Interaction, pvm: str):
        try:
            paiva_obj = datetime.datetime.strptime(pvm.strip(), "%d.%m.").replace(year=2024)
            siisti_pvm = paiva_obj.strftime("%d.%m.")

            if not hasattr(self.bot, "db"):
                return await it.response.send_message("❌ Tietokantayhteyttä ei löydy.", ephemeral=True)

            await self.bot.db.synttarit.update_one(
                {"user_id": it.user.id},
                {"$set": {"pvm": siisti_pvm, "nimi": it.user.display_name}},
                upsert=True
            )
            await it.response.send_message(f"✅ Syntymäpäiväsi **{siisti_pvm}** on tallennettu!", ephemeral=True)
        except ValueError:
            await it.response.send_message("❌ Virheellinen päivämäärä! Käytä muotoa PP.KK. (esim. 24.12. tai 05.01.)", ephemeral=True)

    @app_commands.command(name="synttarit_kanava", description="Aseta kanava syntymäpäiväilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, it: discord.Interaction, kanava: discord.TextChannel):
        if not hasattr(self.bot, "config_col"):
            return await it.response.send_message("❌ Tietokantayhteyttä ei löydy.", ephemeral=True)

        await self.bot.config_col.update_one(
            {"guild_id": it.guild.id},
            {"$set": {"synttari_kanava": kanava.id}},
            upsert=True
        )
        await it.response.send_message(f"✅ Syntymäpäiväilmoitukset asetettu kanavalle: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="synttarit_laheta", description="Testaa ja lähetä tämän päivän synttärit heti manuaalisesti.")
    @app_commands.checks.has_permissions(administrator=True)
    async def laheta_heti(self, it: discord.Interaction):
        await it.response.defer(ephemeral=True)
        maara = await self.suorita_tarkistus()
        await it.followup.send(f"✅ Synttäritarkistus ajettu manuaalisesti! Lähetettiin **{maara}** ilmoitusta.", ephemeral=True)

    @app_commands.command(name="synttarit_lista", description="Näytä kaikki botille tallennetut syntymäpäivät (näkyy vain sinulle).")
    async def lista(self, it: discord.Interaction):
        if not hasattr(self.bot, "db"):
            return await it.response.send_message("❌ Tietokantayhteyttä ei löydy.", ephemeral=True)

        synttarit_cursor = self.bot.db.synttarit.find({})
        synttarit_list = await synttarit_cursor.to_list(length=200)

        if not synttarit_list:
            return await it.response.send_message("ℹ️ Tietokannassa ei ole vielä tallennettuja syntymäpäiviä.", ephemeral=True)

        teksti = "🎂 **Kaikki tallennetut syntymäpäivät:**\n\n"
        for s in synttarit_list:
            nimi = s.get("nimi", "Tuntematon")
            pvm = s.get("pvm", "??.??")
            user_id = s.get("user_id")
            teksti += f"• **{nimi}** (<@{user_id}>): `{pvm}`\n"

        if len(teksti) > 2000:
            teksti = teksti[:1990] + "\n..."

        await it.response.send_message(teksti, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Synttarit(bot))