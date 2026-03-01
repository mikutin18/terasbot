import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import asyncio
import time
import logging

logger = logging.getLogger('terasbot')

def laske_kesto(aloitusaika):
    if not aloitusaika: return "0min"
    kulunut = time.time() - aloitusaika
    t = int(kulunut // 3600)
    m = int((kulunut % 3600) // 60)
    return f"{t}h {m}min" if t > 0 else f"{m}min"

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.kick_loop.start()

    def cog_unload(self):
        self.kick_loop.cancel()

    async def hae_kick_data(self, nimi: str):
        """Hakee striimaajan tiedot Kickin rajapinnasta."""
        url = f"https://kick.com/api/v1/channels/{nimi.lower()}"
        # Selain-headerit ovat välttämättömiä, jotta Kick ei blokkaa bottia
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Accept": "application/json"
        }
        try:
            async with self.bot.session.get(url, headers=headers, timeout=15) as r:
                if r.status == 200:
                    return await r.json()
                elif r.status == 404:
                    return None
                else:
                    logger.warning(f"Kick API palautti statuksen {r.status} käyttäjälle {nimi}")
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
                
                # Tarkistetaan onko tästä striimistä jo aktiivinen hälytys
                ilmoitettu = await self.bot.sent_alerts_col.find_one({"stream_key": stream_key})

                # --- TAPAHTUMA: STRIIMI ALKOI ---
                if on_livena and not ilmoitettu:
                    guild = self.bot.get_guild(guild_id)
                    if not guild: continue
                    
                    conf = await self.bot.config_col.find_one({"guild_id": guild_id}) or {}
                    # Priorisoidaan tervetulokanavaa tai määritettyä ilmoituskanavaa
                    chan_id = conf.get("welcome_channel") or conf.get("channel_id")
                    chan = guild.get_channel(chan_id)

                    if chan:
                        kategoriat = ls.get("categories", [])
                        kat_nimi = kategoriat[0].get("name", "Määrittelemätön") if kategoriat else "Määrittelemätön"
                        
                        embed = discord.Embed(
                            title=ls.get("session_title", "Kick-striimi alkoi!"),
                            url=f"https://kick.com/{nimi}",
                            color=0x53FC18 # Kickin vihreä
                        )
                        embed.set_author(name=f"{nimi} on livenä Kickissä!")
                        embed.add_field(name="Kategoria", value=kat_nimi, inline=True)
                        embed.add_field(name="Kesto", value="0min", inline=True)
                        
                        thumbnail = ls.get("thumbnail", {}).get("url")
                        if thumbnail:
                            # Lisätään aikaleima thumbnailliin välimuistin ohittamiseksi
                            embed.set_image(url=f"{thumbnail}?t={int(time.time())}")

                        ping_id = conf.get("member_role_id")
                        content = f"<@&{ping_id}>" if ping_id else ""
                        
                        try:
                            msg = await chan.send(content=content, embed=embed)
                            await self.bot.sent_alerts_col.update_one(
                                {"stream_key": stream_key},
                                {"$set": {
                                    "msg_id": msg.id,
                                    "channel_id": chan.id,
                                    "aloitusaika": time.time()
                                }},
                                upsert=True
                            )
                        except Exception as e:
                            logger.error(f"Kick-ilmoituksen lähetys epäonnistui: {e}")

                # --- TAPAHTUMA: STRIIMI JATKUU (Päivitetään kesto) ---
                elif on_livena and ilmoitettu:
                    try:
                        # Päivitetään kesto viestiin kerran kahdessa minuutissa
                        guild = self.bot.get_guild(guild_id)
                        chan = guild.get_channel(ilmoitettu["channel_id"])
                        msg = await chan.fetch_message(ilmoitettu["msg_id"])
                        
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        embed = msg.embeds[0]
                        embed.set_field_at(1, name="Kesto", value=kesto, inline=True)
                        
                        await msg.edit(embed=embed)
                    except:
                        pass

                # --- TAPAHTUMA: STRIIMI PÄÄTTYI ---
                elif not on_livena and ilmoitettu:
                    try:
                        guild = self.bot.get_guild(guild_id)
                        chan = guild.get_channel(ilmoitettu["channel_id"])
                        msg = await chan.fetch_message(ilmoitettu["msg_id"])
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        
                        if msg.embeds:
                            embed = msg.embeds[0]
                            embed.color = discord.Color.dark_grey()
                            embed.set_author(name=f"{nimi} - Striimi päättyi")
                            embed.set_image(url=None)
                            await msg.edit(content=f"🏁 **Kick-striimi päättyi.** Kesto: {kesto}", embed=embed)
                    except:
                        pass
                    
                    await self.bot.sent_alerts_col.delete_one({"stream_key": stream_key})

                # Pieni viive kanavien välillä, ettei Kick suutu
                await asyncio.sleep(1.5) 
                
        except Exception as e:
            logger.error(f"Virhe kick_loopissa: {e}")

    @kick_loop.before_loop
    async def before_kick_loop(self):
        await self.bot.wait_until_ready()

    # --- KOMENNOT ---

    @app_commands.command(name="kick_lisaa", description="Lisää Kick-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def kick_lisaa(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        data = await self.hae_kick_data(nimi)
        
        if not data:
            return await interaction.followup.send(f"❌ Käyttäjää '{nimi}' ei löytynyt tai Kick estää haun (kokeile myöhemmin uudelleen).")

        # Tallennetaan nimi aina pienellä tietokantaan vertailun helpottamiseksi
        puhdas_nimi = nimi.lower().strip()
        await self.bot.kick_col.update_one(
            {"guild_id": interaction.guild.id, "nimi": puhdas_nimi},
            {"$set": {"nimi": puhdas_nimi, "guild_id": interaction.guild.id}},
            upsert=True
        )
        await interaction.followup.send(f"✅ **{nimi}** lisätty Kick-seurantaan!")

    @app_commands.command(name="kick_lista", description="📜 Näytä kaikki seurattavat Kick-kanavat")
    async def kick_lista(self, interaction: discord.Interaction):
        data = await self.bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(None)
        
        if not data:
            return await interaction.response.send_message("❌ Ei seurattavia Kick-kanavia.", ephemeral=True)
        
        fmt = "\n".join([f"• [{d['nimi']}](https://kick.com/{d['nimi']})" for d in data])
        embed = discord.Embed(title="💚 Seurattavat Kick-kanavat", description=fmt, color=0x53FC18)
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Kick(bot))
