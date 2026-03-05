import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import random

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.automaatio_looppi.start()

    def cog_unload(self):
        self.automaatio_looppi.cancel()

    # Tarkistetaan tilanne kerran tunnissa (tai tarkemmin jos halutaan)
    @tasks.loop(minutes=60)
    async def automaatio_looppi(self):
        nyt = datetime.datetime.now()
        tunti = nyt.hour
        viikonpaiva = nyt.weekday() # 0 = Maanantai, 4 = Perjantai, 6 = Sunnuntai
        
        # MUISTA VAIHTAA PALVELIN ID TÄHÄN
        guild_id = 123456789012345678 
        config = await self.bot.config_col.find_one({"guild_id": guild_id})
        
        if not (config and "suggest_channel_id" in config):
            return
            
        channel = self.bot.get_channel(int(config["suggest_channel_id"]))
        if not channel:
            return

        # --- 1. PÄIVÄN KYSYMYS (Joka päivä klo 12) ---
        if tunti == 12:
            kysymykset = ["PC vai Konsoli?", "Kissa vai koira?", "Paras peli?"]
            valittu = random.choice(kysymykset)
            embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{valittu}**", color=0x2d55ff)
            v = await channel.send(embed=embed)
            await v.add_reaction("✅")
            await v.add_reaction("❌")

        # --- 2. MAANANTAI-TSEMPPI (Klo 09) ---
        elif viikonpaiva == 0 and tunti == 9:
            embed = discord.Embed(title="☕ Maanantai", description="Uusi viikko, uudet kujeet! Tsemppiä kaikille viikkoon! 💪", color=0x5865F2)
            await channel.send(embed=embed)

        # --- 3. PERJANTAI-FIILIS (Klo 16) ---
        elif viikonpaiva == 4 and tunti == 16:
            embed = discord.Embed(title="🎉 Perjantai!", description="Viikonloppu alkaa! Mitä aiotte pelata tai tehdä tänä viikonloppuna?", color=0x1DB954)
            await channel.send(embed=embed)

    # ... pidetään loput komennot (kysy_nyt, tiketit jne.) täsmälleen samoina ...
