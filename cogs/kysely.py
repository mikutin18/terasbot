# -*- coding: utf-8 -*-
import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import pytz

class KyselyLomake(discord.ui.Modal, title='Luo uusi äänestys'):
    kysymys = discord.ui.TextInput(
        label='Kysymys',
        style=discord.TextStyle.short,
        placeholder='Mitä haluat kysyä?',
        required=True,
        max_length=256
    )
    vaihtoehdot = discord.ui.TextInput(
        label='Vaihtoehdot (erota pilkulla, max 10)',
        style=discord.TextStyle.paragraph,
        placeholder='Kyllä, Ei, Ehkä',
        required=True,
        max_length=1000
    )

    async def on_submit(self, interaction: discord.Interaction):
        v_lista = [v.strip() for v in self.vaihtoehdot.value.split(',') if v.strip()]
        
        if len(v_lista) > 10:
            return await interaction.response.send_message("❌ Enintään 10 vaihtoehtoa!", ephemeral=True)
        if len(v_lista) < 2:
            return await interaction.response.send_message("❌ Anna vähintään kaksi vaihtoehtoa!", ephemeral=True)

        # Luodaan Discord-natiivi äänestys, joka kestää 24 tuntia
        poll = discord.Poll(
            question=self.kysymys.value,
            duration=datetime.timedelta(hours=24),
            multiple=False
        )
        
        for v in v_lista:
            poll.add_answer(text=v[:55]) # Discord sallii maksimissaan 55 merkkiä vastausvaihtoehdolle

        await interaction.response.send_message(poll=poll)


class Kysely(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.automaattinen_kysely.start() 

    def cog_unload(self):
        self.automaattinen_kysely.cancel()

    @app_commands.command(name="kysely", description="📊 Luo 24h kestävä natiivi äänestys kanavalle")
    async def kysely_cmd(self, interaction: discord.Interaction):
        await interaction.response.send_modal(KyselyLomake())

    # Ajastettu tehtävä tarkistaa ajan kerran minuutissa
    @tasks.loop(minutes=1)
    async def automaattinen_kysely(self):
        tz = pytz.timezone('Europe/Helsinki')
        nyt = datetime.datetime.now(tz)
        
        # 6 = Sunnuntai. Tarkistetaan onko kello tasan 12:00
        if nyt.weekday() == 6 and nyt.hour == 12 and nyt.minute == 0:
            await self.laheta_viikonloppukysely()

    @automaattinen_kysely.before_loop
    async def before_automaattinen_kysely(self):
        await self.bot.wait_until_ready()

    async def laheta_viikonloppukysely(self):
        KANAVA_ID = 1555148818599772160
        kanava = self.bot.get_channel(KANAVA_ID)
        if not kanava:
            return

        # Luodaan automaattinen viikonloppuäänestys 24 tunnin kestolla
        poll = discord.Poll(
            question="Miten viikonloppu on sujunut?",
            duration=datetime.timedelta(hours=24),
            multiple=False
        )
        poll.add_answer(text="Hyvin")
        poll.add_answer(text="Huonosti")
        poll.add_answer(text="Olisi voinut mennä paremmin")

        await kanava.send(content="📊 **Automaattinen viikkokysely**", poll=poll)

async def setup(bot):
    await bot.add_cog(Kysely(bot))