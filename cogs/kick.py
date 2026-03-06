import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import os
import json
from datetime import datetime

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.session = aiohttp.ClientSession()
        self.seurattavat = [] # Tähän ladataan seurattavat tietokannasta
        self.live_tilat = {} # Seurataan kuka on jo livenä, jotta ei spämmätä
        self.tarkista_kick.start()

    def cog_unload(self):
        self.tarkista_kick.cancel()

    async def hae_kick_tiedot(self, kayttaja):
        # Kick käyttää sisäistä API-osoitettaan
        url = f"https://kick.com/api/v1/channels/{kayttaja.lower()}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        }
        try:
            async with self.session.get(url, headers=headers) as resp:
                if resp.status == 200:
                    return await resp.json()
                return None
        except Exception as e:
            print(f"Virhe Kick-haussa: {e}")
            return None

    @tasks.loop(minutes=1) # Tarkistetaan minuutin välein (optimitu nopeus Kickille)
    async def tarkista_kick(self):
        # Haetaan seurattavat listat (voit yhdistää tämän MongoDB-tietokantaasi)
        # Esimerkkinä käytetään nyt sisäistä listaa
        for kayttaja in self.seurattavat:
            tiedot = await self.hae_kick_tiedot(kayttaja)
            if not tiedot:
                continue

            on_livenä = tiedot.get("livestream") is not None
            
            # Jos striimi alkoi juuri
            if on_livenä and not self.live_tilat.get(kayttaja, False):
                self.live_tilat[kayttaja] = True
                await self.laheta_ilmoitus(tiedot)
            
            # Jos striimi loppui
            elif not on_livenä and self.live_tilat.get(kayttaja, False):
                self.live_tilat[kayttaja] = False

    async def laheta_ilmoitus(self, tiedot):
        kayttaja = tiedot['user']['username']
        otsikko = tiedot['livestream']['session_title']
        peli = tiedot['recent_categories'][0]['name'] if tiedot['recent_categories'] else "Ei kategoriaa"
        kuva = tiedot['livestream']['thumbnail']['url']

        # Haetaan ilmoituskanava admin-asetuksista
        config = await self.bot.config_col.find_one({"guild_id": {"$exists": True}})
        if not config or "twitch_channel_id" not in config: # Käytetään samaa kanavaa kuin Twitchille
            return

        kanava = self.bot.get_channel(int(config["twitch_channel_id"]))
        if kanava:
            embed = discord.Embed(
                title=f"💚 {kayttaja} on nyt LIVENÄ KICKISSÄ!",
                description=f"**{otsikko}**\n\nPeli: {peli}",
                url=f"https://kick.com/{kayttaja}",
                color=0x53fc18,
                timestamp=datetime.utcnow()
            )
            embed.set_image(url=kuva)
            await kanava.send(content=f"@everyone {kayttaja} aloitti Kick-striimin!", embed=embed)

    @app_commands.command(name="kick_lisaa", description="💚 Lisää Kick-käyttäjä seurantaan")
    async def kick_add(self, interaction: discord.Interaction, nimi: str):
        if nimi.lower() not in self.seurattavat:
            self.seurattavat.append(nimi.lower())
            await interaction.response.send_message(f"✅ **{nimi}** lisätty Kick-seurantaan!")
        else:
            await interaction.response.send_message(f"❌ {nimi} on jo listalla.")

    @app_commands.command(name="kick_lista", description="📜 Näytä kaikki seurattavat Kick-käyttäjät")
    async def kick_list(self, interaction: discord.Interaction):
        if not self.seurattavat:
            return await interaction.response.send_message("Lista on tyhjä.")
        await interaction.response.send_message(f"Seurattavat Kick-kanavat: {', '.join(self.seurattavat)}")

async def setup(bot):
    await bot.add_cog(Kick(bot))
