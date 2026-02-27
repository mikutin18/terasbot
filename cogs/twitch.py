import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import asyncio
import time
import json
import logging

logger = logging.getLogger('terasbot')

TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")

def laske_kesto(aloitusaika):
    if not aloitusaika: return "0min"
    kulunut = time.time() - aloitusaika
    t = int(kulunut // 3600)
    m = int((kulunut % 3600) // 60)
    return f"{t}h {m}min" if t > 0 else f"{m}min"

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.twitch_token = None
        self.twitch_token_expires = 0
        self.eventsub_session_id = None
        self.conduit_id = None
        self._reconnect_delay = 5  # Aloitetaan 5 sekunnin viiveellä
        
        self.ws_task = self.bot.loop.create_task(self.eventsub_websocket_task())
        self.kesto_loop.start()

    def cog_unload(self):
        self.ws_task.cancel()
        self.kesto_loop.cancel()

    async def hae_twitch_token(self):
        if self.twitch_token and time.time() < self.twitch_token_expires: 
            return self.twitch_token
        url = "https://id.twitch.tv/oauth2/token"
        params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
        async with self.bot.session.post(url, params=params) as resp:
            if resp.status == 200:
                d = await resp.json()
                self.twitch_token = d["access_token"]
                self.twitch_token_expires = time.time() + d["expires_in"] - 60
                return self.twitch_token
        return None

    async def hae_twitch_user(self, login_name):
        token = await self.hae_twitch_token()
        headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
        async with self.bot.session.get(f"https://api.twitch.tv/helix/users?login={login_name}", headers=headers) as r:
            if r.status == 200:
                d = await r.json()
                if d.get("data"):
                    return d["data"][0]
        return None

    async def hae_tai_luo_conduit(self, token):
        headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        async with self.bot.session.get("https://api.twitch.tv/helix/eventsub/conduits", headers=headers) as r:
            if r.status == 200:
                data = await r.json()
                if data.get("data"):
                    return data["data"][0]["id"]
                    
        payload = {"shard_count": 1}
        async with self.bot.session.post("https://api.twitch.tv/helix/eventsub/conduits", headers=headers, json=payload) as r:
            if r.status == 200:
                data = await r.json()
                return data["data"][0]["id"]
            else:
                err = await r.text()
                logger.error(f"Virhe luotaessa conduitia: {err}")
        return None

    async def paivita_conduit_shard(self, token, conduit_id, session_id):
        headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        payload = {
            "conduit_id": conduit_id,
            "shards": [
                {
                    "id": "0",
                    "transport": {
                        "method": "websocket",
                        "session_id": session_id
                    }
                }
            ]
        }
        async with self.bot.session.patch("https://api.twitch.tv/helix/eventsub/conduits/shards", headers=headers, json=payload) as r:
            if r.status not in [200, 202]:
                err = await r.text()
                logger.error(f"Virhe päivitettäessä shardia: {err}")
                return False
            return True

    async def eventsub_websocket_task(self, url="wss://eventsub.wss.twitch.tv/ws"):
        await self.bot.wait_until_ready()
        
        while not self.bot.is_closed():
            try:
                token = await self.hae_twitch_token()
                if not self.conduit_id:
                    self.conduit_id = await self.hae_tai_luo_conduit(token)
                    if self.conduit_id:
                        logger.info(f"Conduit ID haettu: {self.conduit_id}")
                    else:
                        logger.error("Conduit ID:tä ei saatu, odotetaan...")
                        await asyncio.sleep(10)
                        continue

                logger.info("Yhdistetään Twitch EventSubiin (Conduit)...")
                
                # Nollataan viive onnistuneen yhdistämisyrityksen alussa
                self._reconnect_delay = 5 
                
                async with self.bot.session.ws_connect(url) as ws:
                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            data = json.loads(msg.data)
                            msg_type = data['metadata']['message_type']

                            if msg_type == 'session_welcome':
                                self.eventsub_session_id = data['payload']['session']['id']
                                logger.info(f"EventSub yhdistetty! Session ID: {self.eventsub_session_id}")
                                
                                onnistui = await self.paivita_conduit_shard(token, self.conduit_id, self.eventsub_session_id)
                                if onnistui:
                                    await self.tilaa_kaikki_striimit()
                                else:
                                    logger.error("Conduit shardin päivitys epäonnistui. Yhdistetään uudelleen...")
                                    break # Pakotetaan uusi yhdistäminen
                            
                            elif msg_type == 'session_reconnect':
                                url = data['payload']['session']['reconnect_url']
                                logger.info("Twitch pyysi yhdistämään uudelleen uuteen URL-osoitteeseen.")
                                break 

                            elif msg_type == 'notification':
                                await self.kasittele_eventsub_ilmoitus(data['payload'])
                        
                        elif msg.type in (aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                             logger.warning(f"WebSocket yhteys katkesi: {msg.data}")
                             break

            except aiohttp.ClientResponseError as e:
                if e.status == 429:
                    # Exponential backoff, jos saadaan 429
                    logger.error(f"EventSub yhteysvirhe 429 (Too Many Requests). Odotetaan {self._reconnect_delay} sekuntia...")
                    await asyncio.sleep(self._reconnect_delay)
                    self._reconnect_delay = min(self._reconnect_delay * 2, 60) # Max odotus 60s
                else:
                    logger.error(f"EventSub yhteysvirhe (ClientResponseError): {e}")
                    await asyncio.sleep(5)
            except Exception as e:
                logger.error(f"EventSub yhteysvirhe: {e}")
                await asyncio.sleep(5)

    async def tilaa_striimi_tapahtumat(self, twitch_id):
        if not self.conduit_id: return
        token = await self.hae_twitch_token()
        headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        
        for tyyppi in ["stream.online", "stream.offline"]:
            payload = {
                "type": tyyppi, "version": "1",
                "condition": {"broadcaster_user_id": str(twitch_id)},
                "transport": {"method": "conduit", "conduit_id": self.conduit_id}
            }
            async with self.bot.session.post("https://api.twitch.tv/helix/eventsub/subscriptions", headers=headers, json=payload) as r:
                if r.status not in [202, 409]: 
                    err = await r.text()
                    logger.error(f"Virhe tilattaessa {tyyppi} ID:lle {twitch_id}. Koodi: {r.status} - {err}")

    async def tilaa_kaikki_striimit(self):
        docs = await self.bot.twitch_col.find({}).to_list(None)
        unikit_id = list(set([d.get("twitch_id") for d in docs if d.get("twitch_id")]))
        
        # Lisätään pieni viive tilauksien väliin, ettei tule heti 429
        for t_id in unikit_id:
            await self.tilaa_striimi_tapahtumat(t_id)
            await asyncio.sleep(0.5) 
        logger.info(f"Tilattu {len(unikit_id)} Twitch-kanavaa EventSub Conduittiin.")

    async def kasittele_eventsub_ilmoitus(self, payload):
        event = payload['event']
        sub_type = payload['subscription']['type']
        twitch_login = event['broadcaster_user_login']
        twitch_id = event['broadcaster_user_id']
        
        logger.info(f"TWITCH TUTKA: Saatiin ilmoitus! Tyyppi: {sub_type} | Kanava: {twitch_login}")

        seuraajat = await self.bot.twitch_col.find({"twitch_id": twitch_id}).to_list(None)
        if not seuraajat: return

        if sub_type == 'stream.online':
            token = await self.hae_twitch_token()
            headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
            info = {"title": "Livenä!", "game": "Määrittelemätön", "user": event['broadcaster_user_name'], "url": f"https://twitch.tv/{twitch_login}", "img": "", "color": 0x9146FF}
            
            async with self.bot.session.get(f"https://api.twitch.tv/helix/streams?user_id={twitch_id}", headers=headers) as r:
                if r.status == 200:
                    data = await r.json()
                    if data.get("data"):
                        s = data["data"][0]
                        info["title"] = s['title']
                        info["game"] = s['game_name']
                        info["img"] = s['thumbnail_url'].replace('{width}x{height}', '1280x720')

            for db_rivi in seuraajat:
                guild_id = db_rivi["guild_id"]
                stream_id = f"{guild_id}-twitch-{twitch_login}"
                
                if await self.bot.sent_alerts_col.find_one({"stream_key": stream_id}): continue

                conf = await self.bot.config_col.find_one({"guild_id": guild_id}) or {}
                guild = self.bot.get_guild(guild_id)
                if not guild: continue
                
                # HUOM: Varmistetaan, että ilmoituskanava on asetettu!
                channel_id = conf.get("channel_id")
                if not channel_id:
                    logger.warning(f"Kanavaa ei ole asetettu Twitch-ilmoituksille palvelimella {guild.name}")
                    continue

                chan = guild.get_channel(channel_id)
                
                if chan:
                    emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                    emb.set_author(name=f"{info['user']} on livenä!")
                    emb.add_field(name="Peli", value=info["game"], inline=True)
                    emb.add_field(name="Kesto", value="0min", inline=True)
                    if info["img"]: emb.set_image(url=info["img"])
                    
                    p_id = conf.get('ping_role_id')
                    msg = await chan.send(content=f"<@&{p_id}>" if p_id else "", embed=emb)
                    await self.bot.sent_alerts_col.update_one({"stream_key": stream_id}, {"$set": {"msg_id": msg.id, "aloitusaika": time.time(), "channel_id": chan.id}}, upsert=True)

        elif sub_type == 'stream.offline':
            for db_rivi in seuraajat:
                guild_id = db_rivi["guild_id"]
                stream_id = f"{guild_id}-twitch-{twitch_login}"
                ilmoitettu = await self.bot.sent_alerts_col.find_one({"stream_key": stream_id})
                if ilmoitettu:
                    kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                    try:
                        guild = self.bot.get_guild(guild_id)
                        if guild:
                            chan = guild.get_channel(ilmoitettu["channel_id"])
                            msg = await chan.fetch_message(ilmoitettu["msg_id"])
                            e = msg.embeds[0]
                            e.color = discord.Color.dark_grey()
                            e.set_image(url=None)
                            e.set_author(name=f"{e.author.name.split(' on ')[0]} - Loppu.")
                            await msg.edit(content=f"🏁 *Striimi päättyi. Kesto: {kesto}*", embed=e)
                    except: pass
                    await self.bot.sent_alerts_col.delete_one({"stream_key": stream_id})

    @tasks.loop(seconds=60)
    async def kesto_loop(self):
        try:
            ilmoitukset = await self.bot.sent_alerts_col.find({}).to_list(None)
            for ilm in ilmoitukset:
                kesto = laske_kesto(ilm.get("aloitusaika"))
                try:
                    g_id = int(ilm["stream_key"].split("-")[0])
                    c_id = ilm.get("channel_id")
                    if c_id:
                        guild = self.bot.get_guild(g_id)
                        if guild:
                            chan = guild.get_channel(c_id)
                            msg = await chan.fetch_message(ilm["msg_id"])
                            e = msg.embeds[0]
                            e.set_field_at(1, name="Kesto", value=kesto)
                            await msg.edit(content=f"🔴 **Livenä: {kesto}**", embed=e)
                except: pass
                await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Virhe kesto_loopissa: {e}")

    @kesto_loop.before_loop
    async def before_kesto_loop(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="twitch_lisaa", description="Lisää Twitch-kanava seurantaan (EventSub)")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_lisaa(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        user_data = await self.hae_twitch_user(nimi.lower())
        if not user_data:
            return await interaction.followup.send(f"❌ Käyttäjää '{nimi}' ei löydy Twitchistä.")
        
        t_id = user_data["id"]
        t_login = user_data["login"]
        
        await self.bot.twitch_col.update_one(
            {"guild_id": interaction.guild.id, "nimi": t_login}, 
            {"$set": {"nimi": t_login, "twitch_id": t_id, "guild_id": interaction.guild.id}}, 
            upsert=True
        )
        await self.tilaa_striimi_tapahtumat(t_id)
        await interaction.followup.send(f"✅ **{user_data['display_name']}** lisätty viiveettömään EventSub-seurantaan!")

    @app_commands.command(name="twitch_massalisaa", description="Lisää useita Twitch-kanavia kerralla (erottele välilyönnillä tai pilkulla)")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_massalisaa(self, interaction: discord.Interaction, nimet: str):
        await interaction.response.defer()
        
        kanava_lista = [n.strip() for n in nimet.replace(',', ' ').split() if n.strip()]
        lisatyt = []
        epaonnistuneet = []
        
        for nimi in kanava_lista:
            user_data = await self.hae_twitch_user(nimi.lower())
            if not user_data:
                epaonnistuneet.append(nimi)
                continue
                
            t_id = user_data["id"]
            t_login = user_data["login"]
            
            await self.bot.twitch_col.update_one(
                {"guild_id": interaction.guild.id, "nimi": t_login}, 
                {"$set": {"nimi": t_login, "twitch_id": t_id, "guild_id": interaction.guild.id}}, 
                upsert=True
            )
            
            await self.tilaa_striimi_tapahtumat(t_id)
            lisatyt.append(user_data['display_name'])
            await asyncio.sleep(0.5) # Lisätty viivettä myös tähän!
            
        vastaus = ""
        if lisatyt:
            vastaus += f"✅ **Lisätty seurantaan ({len(lisatyt)} kpl):** {', '.join(lisatyt)}\n"
        if epaonnistuneet:
            vastaus += f"❌ **Ei löydetty Twitchistä ({len(epaonnistuneet)} kpl):** {', '.join(epaonnistuneet)}"
            
        if not vastaus:
            vastaus = "⚠️ Et antanut yhtään kelvollista nimeä."
            
        await interaction.followup.send(vastaus)

    # LISÄTTY PUUTTUVA KOMENTO KANAVAN ASETTAMISEEN!
    @app_commands.command(name="aseta_twitch_kanava", description="Aseta kanava, jonne Twitch-ilmoitukset lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_twitch_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Twitch-livelinkit lähetetään jatkossa kanavalle {kanava.mention}!", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Twitch(bot))
