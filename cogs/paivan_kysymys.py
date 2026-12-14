# -*- coding: utf-8 -*-
import datetime
import os
import random
import discord
from discord import app_commands
from discord.ext import commands, tasks
import pytz  # type: ignore


async def hae_ja_paivita_kysymys(bot, guild_id: int) -> str:
    """Lukee kysymykset.txt-tiedoston ja valitsee sieltä sellaisen kysymyksen, jota ei ole vielä käytetty."""
    nykyinen_hakemisto = os.path.dirname(os.path.abspath(__file__))
    tiedostopolku = os.path.join(nykyinen_hakemisto, "kysymykset.txt")

    kaikki_kysymykset = []
    if os.path.exists(tiedostopolku):
        try:
            with open(tiedostopolku, "r", encoding="utf-8") as f:
                kaikki_kysymykset = [rivi.strip() for rivi in f.readlines() if rivi.strip()]
        except Exception as e:
            print(f"Virhe kysymykset.txt-tiedoston lukemisessa: {e}")

    if not kaikki_kysymykset:
        return "Mitä kuuluu päivääsi?"

    # Haetaan tietokannasta jo käytetyt kysymykset tälle palvelimelle
    config = await bot.config_col.find_one({"guild_id": guild_id})
    kaytetyt = config.get("kaytetyt_kysymykset", []) if config else []

    # Suodatetaan pois jo käytetyt
    jella_olevat = [k for k in kaikki_kysymykset if k not in kaytetyt]

    # Jos kaikki on käyty läpi, nollataan lista ja aloitetaan alusta
    if not jella_olevat:
        kaytetyt = []
        jella_olevat = kaikki_kysymykset

    valittu_kysymys = random.choice(jella_olevat)
    kaytetyt.append(valittu_kysymys)

    # Tallennetaan päivitetyt käytetyt kysymykset kantaan
    await bot.config_col.update_one(
        {"guild_id": guild_id},
        {"$set": {"kaytetyt_kysymykset": kaytetyt}},
        upsert=True
    )

    return valittu_kysymys


class VastausModal(discord.ui.Modal, title="Päivän Kysymys - Vastaus"):
    vastaus = discord.ui.TextInput(
        label="Kirjoita oma vastauksesi",
        placeholder="Kirjoita tähän...",
        style=discord.TextStyle.short,
        max_length=100,
        required=True
    )

    def __init__(self, bot, kysymys_id: str):
        super().__init__()
        self.bot = bot
        self.kysymys_id = kysymys_id

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        user_vastaus = self.vastaus.value.strip()

        await self.bot.db.paivan_kysymys_vastaukset.update_one(
            {"kysymys_id": self.kysymys_id, "user_id": interaction.user.id},
            {"$set": {
                "nimi": interaction.user.display_name,
                "vastaus": user_vastaus,
                "aika": datetime.datetime.now(pytz.timezone("Europe/Helsinki")).isoformat()
            }},
            upsert=True
        )

        await interaction.followup.send(
            f"✅ Vastauksesi **\"{user_vastaus}\"** on tallennettu!",
            ephemeral=True
        )


class KyselyView(discord.ui.View):
    def __init__(self, bot, kysymys_id: str):
        super().__init__(timeout=None)
        self.bot = bot
        self.kysymys_id = kysymys_id

        vastaa_btn = discord.ui.Button(
            label="💬 Vastaa omalla vastauksella",
            style=discord.ButtonStyle.primary,
            custom_id=f"pq_vastaa:{kysymys_id}"
        )
        vastaa_btn.callback = self.vastaa_callback
        self.add_item(vastaa_btn)

        nayta_btn = discord.ui.Button(
            label="📊 Näytä vastaukset",
            style=discord.ButtonStyle.secondary,
            custom_id=f"pq_nayta:{kysymys_id}"
        )
        nayta_btn.callback = self.nayta_callback
        self.add_item(nayta_btn)

    async def vastaa_callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(VastausModal(self.bot, self.kysymys_id))

    async def nayta_callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        if not hasattr(self.bot, "db"):
            return await interaction.followup.send("❌ Tietokantayhteyttä ei löydy.", ephemeral=True)

        cursor = self.bot.db.paivan_kysymys_vastaukset.find({"kysymys_id": self.kysymys_id})
        vastaukset = await cursor.to_list(length=100)

        if not vastaukset:
            return await interaction.followup.send("ℹ️ Ei vastauksia vielä.", ephemeral=True)

        teksti = "📋 **Päivän Kysymyksen vastaukset:**\n\n"
        for v in vastaukset:
            teksti += f"• **{v.get('nimi')}**: {v.get('vastaus')}\n"

        if len(teksti) > 2000:
            teksti = teksti[:1990] + "\n..."

        await interaction.followup.send(teksti, ephemeral=True)


class PaivanKysymys(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.helsinki_tz = pytz.timezone("Europe/Helsinki")
        self.paivan_kysymys_loop.start()

    def cog_unload(self):
        self.paivan_kysymys_loop.cancel()

    async def laheta_kysymys(self, guild_id: int, kanava_id: int, pakota_teksti: str = None):
        guild = self.bot.get_guild(guild_id)
        if not guild:
            return False
        kanava = guild.get_channel(kanava_id)
        if not kanava:
            return False

        now = datetime.datetime.now(self.helsinki_tz)
        kysymys_id = now.strftime("%Y-%m-%d")

        if pakota_teksti:
            kysymys_teksti = pakota_teksti
        else:
            kysymys_teksti = await hae_ja_paivita_kysymys(self.bot, guild_id)

        embed = discord.Embed(
            title="💡 Päivän Kysymys",
            description=f"**{kysymys_teksti}**\n\nKlikkaa alta painiketta ja kirjoita oma vastauksesi!",
            color=0x3498db,
            timestamp=discord.utils.utcnow()
        )
        embed.set_footer(text=f"Kysymys ID: {kysymys_id}")

        view = KyselyView(self.bot, kysymys_id)
        await kanava.send(content="@everyone", embed=embed, view=view)
        return True

    @tasks.loop(time=datetime.time(hour=11, minute=0, tzinfo=pytz.timezone("Europe/Helsinki")))
    async def paivan_kysymys_loop(self):
        await self.bot.wait_until_ready()
        if not hasattr(self.bot, "config_col"):
            return

        async for config in self.bot.config_col.find({"paivan_kysymys_kanava": {"$exists": True}}):
            await self.laheta_kysymys(int(config["guild_id"]), int(config["paivan_kysymys_kanava"]))

    @app_commands.command(name="paivan_kysymys_kanava", description="Aseta kanava automaattiselle päivän kysymykselle")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, it: discord.Interaction, kanava: discord.TextChannel):
        if not hasattr(self.bot, "config_col"):
            return await it.response.send_message("❌ Tietokantayhteyttä ei löydy.", ephemeral=True)

        await self.bot.config_col.update_one(
            {"guild_id": it.guild.id},
            {"$set": {"paivan_kysymys_kanava": kanava.id}},
            upsert=True
        )
        await it.response.send_message(f"✅ Päivän kysymyksen kanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="paivan_kysymys_laheta", description="Testaa ja lähetä päivän kysymys heti manuaalisesti.")
    @app_commands.describe(kysymys="Valinnainen oma kysymys testiin (muuten hakee kysymykset.txt-tiedostosta)")
    @app_commands.checks.has_permissions(administrator=True)
    async def laheta_heti(self, it: discord.Interaction, kysymys: str = None):
        if not hasattr(self.bot, "config_col"):
            return await it.response.send_message("❌ Tietokantayhteyttä ei löydy.", ephemeral=True)

        config = await self.bot.config_col.find_one({"guild_id": it.guild.id})
        if not config or "paivan_kysymys_kanava" not in config:
            return await it.response.send_message("❌ Aseta ensin päivän kysymyksen kanava komennolla `/paivan_kysymys_kanava`!", ephemeral=True)

        kanava_id = int(config["paivan_kysymys_kanava"])
        onnistui = await self.laheta_kysymys(it.guild.id, kanava_id, pakota_teksti=kysymys)

        if onnistui:
            await it.response.send_message("✅ Päivän kysymys lähetetty onnistuneesti määritetylle kanavalle!", ephemeral=True)
        else:
            await it.response.send_message("❌ Kysymyksen lähetys epäonnistui (tarkista kanavan oikeudet tai olemassaolo).", ephemeral=True)


async def setup(bot):
    await bot.add_cog(PaivanKysymys(bot))