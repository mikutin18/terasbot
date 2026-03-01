import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import asyncio
import time
import logging

logger = logging.getLogger('terasbot')

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.kick_loop.start()

    def cog_unload(self):
        self.kick_loop.cancel()

    async def hae_kick_data(self, nimi: str):
        """Hakee striimaajan tiedot Kickin julkisesta rajapinnasta."""
        url = f"https://kick.com/api/v1/channels/{nimi.lower()}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        }
        try:
            # Käytetään botin globaalia aiohttp-sessiota
            async with self.bot.session.get(url, headers=headers, timeout=10) as r:
                if r.status == 200:
                    return await r.json()
                elif r.status == 404:
                    return None
        except Exception as e:
            logger.error(f"Virhe Kick-haussa ({nimi}): {e}")
        return None

    @tasks.loop(minutes=2)
    async def kick_loop(self):
        """Tarkistaa Kick-striimaajien tilan 2 minuutin välein."""
        await self.bot.wait_until_ready()
        
        try:
            # Haetaan kaikki seurattavat Kick-kanavat tietokannasta
            seurattavat = await self.bot.kick_col.find({}).to_list(None)
            
            for kohde in seurattavat:
                nimi = kohde.get("nimi")
                guild_id = kohde.get("guild_id")
                if not nimi or not guild_id: continue

                data = await self.hae_kick_data(nimi)
                if not data: continue

                # Kick API palauttaa 'livestream' objektin jos striimi on päällä
                ls = data.get("livestream")
                on_livena = ls is not None
                stream_key = f"{guild_id}-kick-{nimi.lower()}"
                
                # Tarkistetaan onko tästä striimistä jo lähetetty ilmoitus
                ilmoitettu = await self.bot.sent_alerts_col.find_one({"stream_key": stream_key})

                # --- TAPHTUMA: STRIIMI ALKOI ---
                if on_livena and not ilmoitettu:
                    guild = self.bot.get_guild(guild_id)
                    if not guild: continue
                    
                    conf = await self.bot.config_col.find_one({"guild_id": guild_id}) or {}
                    chan_id = conf.get("channel_id") or conf.get("welcome_channel_id")
                    chan = guild.get_channel(chan_id)

                    if chan:
                        embed = discord.Embed(
                            title=ls.get("session_title", "Kick-striimi alkoi!"),
                            url=f"https://kick.com/{nimi}",
                            color=discord.Color.green()
                        )
                        embed.set_author(name=f"{nimi} on livenä Kickissä!")
                        
                        # Kategorian haku turvallisesti
                        kategoriat = ls.get("categories", [])
                        kat_nimi = kategoriat[0].get("name", "Määrittelemätön") if kategoriat else "Määrittelemätön"
                        embed.add_field(name="Kategoria", value=kat_nimi)
                        
                        thumbnail = ls.get("thumbnail", {}).get("url")
                        if thumbnail:
                            embed.set_image(url=thumbnail)

                        ping_id = conf.get("ping_role_id")
                        content = f"<@&{ping_id}>" if ping_id else ""
                        
                        try:
                            msg = await chan.send(content=content, embed=embed)
                            await self.bot.sent_alerts_col.insert_one({
                                "stream_key": stream_key,
                                "msg_id": msg.id,
                                "channel_id": chan.id,
                                "aloitusaika": time.time()
                            })
                        except Exception as e:
                            logger.error(f"Ilmoituksen lähetys epäonnistui: {e}")

                # --- TAPAHTUMA: STRIIMI PÄÄTTYI ---
                elif not on_livena and ilmoitettu:
                    try:
                        guild = self.bot.get_guild(guild_id)
                        chan = guild.get_channel(ilmoitettu["channel_id"])
                        msg = await chan.fetch_message(ilmoitettu["msg_id"])
                        
                        if msg.embeds:
                            embed = msg.embeds[0]
                            embed.color = discord.Color.dark_grey()
                            embed.set_author(name=f"{nimi} - Striimi päättyi")
                            embed.set_image(url=None)
                            await msg.edit(content="🏁 **Kick-striimi päättyi.**", embed=embed)
                    except Exception:
                        pass # Viesti on saatettu poistaa manuaalisesti
                    
                    await self.bot.sent_alerts_col.delete_one({"stream_key": stream_key})

                await asyncio.sleep(1) # Estetään API-rate limit
        except Exception as e:
            logger.error(f"Virhe kick_loopissa: {e}")

    @kick_loop.before_loop
    async def before_kick_loop(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="kick_lisaa", description="Lisää Kick-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def kick_lisaa(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        data = await self.hae_kick_data(nimi)
        
        if not data:
            return await interaction.followup.send(f"❌ Käyttäjää '{nimi}' ei löytynyt tai Kick estää haun juuri nyt.")

        await self.bot.kick_col.update_one(
            {"guild_id": interaction.guild.id, "nimi": nimi.lower()},
            {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}},
            upsert=True
        )
        await interaction.followup.send(f"✅ **{nimi}** lisätty Kick-seurantaan!")

async def setup(bot):
    await bot.add_cog(Kick(bot))
