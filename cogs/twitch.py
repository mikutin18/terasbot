import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import asyncio
import time
import json
import logging

# Määritetään lokitus
logger = logging.getLogger('terasbot')

# Haetaan ympäristömuuttujat
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")

def laske_kesto(aloitusaika):
    """Laskee kuluneen ajan ja palauttaa sen luettavassa muodossa."""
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
        
        # Käynnistetään taustatehtävät
        self.ws_task = self.bot.loop.create_task(self.eventsub_websocket_task())
        self.kesto_loop.start()

    def cog_unload(self):
        """Pysäyttää tehtävät, jos cog ladataan uudelleen."""
        self.ws_task.cancel()
        self.kesto_loop.cancel()

    async def hae_twitch_token(self):
        """Hakee tai uusii Twitch API -pääsyavaimen."""
        if self.twitch_token and time.time() < self.twitch_token_expires: 
            return self.twitch_token
        
        url = "https://id.twitch.tv/oauth2/token"
        params = {
            "client_id": TWITCH_ID, 
            "client_secret": TWITCH_SECRET, 
            "grant_type": "client_credentials"
        }
        async with self.bot.session.post(url, params=params) as resp:
            if resp.status == 200:
                d = await resp.json()
                self.twitch_token = d["access_token"]
                self.twitch_token_expires = time.time() + d["expires_in"] - 60
                return self.twitch_token
        return None

    async def hae_twitch_users(self, nimet: list):
        """Hakee useita käyttäjiä yhdellä API-kutsulla (max 100 kerralla)."""
        if not nimet: return []
        token = await self.hae_twitch_token()
        headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
        
        # Rakennetaan query-parametrit (login=nimi1&login=nimi2...)
        params = [("login", n.lower()) for n in nimet]
        
        async with self.bot.session.get("https://api.twitch.tv/helix/users", headers=headers, params=params) as r:
            if r.status == 200:
                d = await r.json()
                return d.get("data", [])
        return []

    # === TWITCH EVENTSUB WEBSOCKET ===
    async def eventsub_websocket_task(self, url="wss://eventsub.wss.twitch.tv/ws"):
        """Hoitaa jatkuvan WebSocket-yhteyden Twitchiin."""
        await self.bot.wait_until_ready()
        while not self.bot.is_closed():
            try:
                logger.info(f"Yhdistetään Twitch EventSubiin: {url}")
                async with self.bot.session.ws_connect(url) as ws:
                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            data = json.loads(msg.data)
                            m_metadata = data.get('metadata', {})
                            msg_type = m_metadata.get('message_type')

                            if msg_type == 'session_welcome':
                                self.eventsub_session_id = data['payload']['session']['id']
                                logger.info(f"EventSub yhteys luotu. Session: {self.eventsub_session_id}")
                                await self.tilaa_kaikki_striimit()
                            
                            elif msg_type == 'session_reconnect':
                                url = data['payload']['session']['reconnect_url']
                                logger.info("Twitch pyysi uudelleenyhdistystä uuteen URLiin.")
                                break 

                            elif msg_type == 'notification':
                                await self.kasittele_eventsub_ilmoitus(data['payload'])
                            
                            elif msg_type == 'revocation':
                                logger.warning(f"Tilaus peruttu Twitchin toimesta.")

            except Exception as e:
                logger.error(f"EventSub yhteysvirhe: {e}")
                await asyncio.sleep(10)

    async def tilaa_striimi_tapahtumat(self, twitch_id):
        """Lähettää tilauspyynnön Twitchille tietyn kanavan seurannasta."""
        if not self.eventsub_session_id: return
        token = await self.hae_twitch_token()
        headers = {
            "Client-ID": TWITCH_ID, 
            "Authorization": f"Bearer {token}", 
            "Content-Type": "application/json"
        }
        
        for tyyppi in ["stream.online", "stream.offline"]:
            payload = {
                "type": tyyppi, "version": "1",
                "condition": {"broadcaster_user_id": str(twitch_id)},
                "transport": {"method": "websocket", "session_id": self.eventsub_session_id}
            }
            async with self.bot.session.post("https://api.twitch.tv/helix/eventsub/subscriptions", headers=headers, json=payload) as r:
                if r.status not in [202, 409]:
                    logger.error(f"Virhe tilattaessa {tyyppi} ID:lle {twitch_id}. Koodi: {r.status}")

    async def tilaa_kaikki_striimit(self):
        """Uusii kaikki tietokannassa olevat tilaukset WebSocket-istunnolle."""
        docs = await self.bot.twitch_col.find({}).to_list(None)
        unikit_id = list(set([d.get("twitch_id") for d in docs if d.get("twitch_id")]))
        for t_id in unikit_id:
            await self.tilaa_striimi_tapahtumat(t_id)
            await asyncio.sleep(0.1)
        logger.info(f"Tilattu {len(unikit_id)} Twitch-kanavaa EventSubista.")

    async def kasittele_eventsub_ilmoitus(self, payload):
        """Käsittelee sisääntulevat Online/Offline -tapahtumat."""
        event = payload['event']
        sub_type = payload['subscription']['type']
        twitch_login = event['broadcaster_user_login']
        twitch_id = event['broadcaster_user_id']
        
        seuraajat = await self.bot.twitch_col.find({"twitch_id": twitch_id}).to_list(None)
        if not seuraajat: return

        if sub_type == 'stream.online':
            token = await self.hae_twitch_token()
            headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
            info = {
                "title": "Livenä!", "game": "Määrittelemätön", 
                "user": event['broadcaster_user_name'], 
                "url": f"https://twitch.tv/{twitch_login}", 
                "img": "", "color": 0x9146FF
            }
            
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
                chan = guild.get_channel(conf.get("channel_id"))
                
                if chan:
                    emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                    emb.set_author(name=f"{info['user']} on livenä!")
                    emb.add_field(name="Peli", value=info["game"], inline=True)
                    emb.add_field(name="Kesto", value="0min", inline=True)
                    if info["img"]: emb.set_image(url=f"{info['img']}?t={int(time.time())}")
                    
                    p_id = conf.get('ping_role_id')
                    msg = await chan.send(content=f"<@&{p_id}>" if p_id else "", embed=emb)
                    await self.bot.sent_alerts_col.update_one(
                        {"stream_key": stream_id}, 
                        {"$set": {"msg_id": msg.id, "aloitusaika": time.time(), "channel_id": chan.id}}, 
                        upsert=True
                    )

        elif sub_type == 'stream.offline':
            for db_rivi in seuraajat:
                guild_id = db_rivi["guild_id"]
                stream_id = f"{guild_id}-twitch-{twitch_login}"
                ilmoitettu = await self.bot.sent_alerts_col.find_one_and_delete({"stream_key": stream_id})
                
                if ilmoitettu:
                    try:
                        guild = self.bot.get_guild(guild_id)
                        chan = guild.get_channel(ilmoitettu["channel_id"])
                        msg = await chan.fetch_message(ilmoitettu["msg_id"])
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        
                        e = msg.embeds[0]
                        e.color = discord.Color.dark_grey()
                        e.set_image(url=None)
                        clean_name = e.author.name.replace(" on livenä!", "")
                        e.set_author(name=f"{clean_name} - Striimi päättyi")
                        
                        await msg.edit(content=f"🏁 **Striimi päättyi.** Kesto: {kesto}", embed=e)
                    except: pass

    @tasks.loop(seconds=60)
    async def kesto_loop(self):
        """Päivittää aktiivisten ilmoitusten kestot kerran minuutissa."""
        ilmoitukset = await self.bot.sent_alerts_col.find({}).to_list(None)
        for ilm in ilmoitukset:
            try:
                g_id = int(ilm["stream_key"].split("-")[0])
                guild = self.bot.get_guild(g_id)
                if not guild: continue
                
                chan = guild.get_channel(ilm["channel_id"])
                msg = await chan.fetch_message(ilm["msg_id"])
                
                kesto = laske_kesto(ilm.get("aloitusaika"))
                e = msg.embeds[0]
                e.set_field_at(1, name="Kesto", value=kesto)
                
                await msg.edit(content=f"🔴 **Livenä: {kesto}**", embed=e)
            except discord.NotFound:
                await self.bot.sent_alerts_col.delete_one({"msg_id": ilm["msg_id"]})
            except Exception:
                pass
            await asyncio.sleep(0.2)

    @kesto_loop.before_loop
    async def before_kesto_loop(self):
        await self.bot.wait_until_ready()

    # === KOMENNOT ===

    @app_commands.command(name="twitch_lisaa", description="Lisää Twitch-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_lisaa(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        users = await self.hae_twitch_users([nimi])
        if not users:
            return await interaction.followup.send(f"❌ Käyttäjää '{nimi}' ei löydy.")
        
        u = users[0]
        await self.bot.twitch_col.update_one(
            {"guild_id": interaction.guild.id, "nimi": u["login"]}, 
            {"$set": {"nimi": u["login"], "twitch_id": u["id"], "guild_id": interaction.guild.id}}, 
            upsert=True
        )
        await self.tilaa_striimi_tapahtumat(u["id"])
        await interaction.followup.send(f"✅ **{u['display_name']}** lisätty seurantaan!")

    @app_commands.command(name="twitch_massalisaa", description="Lisää useita kanavia kerralla")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_massalisaa(self, interaction: discord.Interaction, nimet: str):
        await interaction.response.defer()
        lista = [n.strip() for n in nimet.replace(',', ' ').split() if n.strip()]
        if not lista: return await interaction.followup.send("⚠️ Anna vähintään yksi nimi.")

        found_users = await self.hae_twitch_users(lista)
        found_logins = [u["login"] for u in found_users]
        
        lisatyt = []
        for u in found_users:
            await self.bot.twitch_col.update_one(
                {"guild_id": interaction.guild.id, "nimi": u["login"]}, 
                {"$set": {"nimi": u["login"], "twitch_id": u["id"], "guild_id": interaction.guild.id}}, 
                upsert=True
            )
            await self.tilaa_striimi_tapahtumat(u["id"])
            lisatyt.append(u['display_name'])
        
        epaonnistuneet = [n for n in lista if n.lower() not in found_logins]
        vastaus = ""
        if lisatyt: vastaus += f"✅ **Lisätty ({len(lisatyt)}):** {', '.join(lisatyt)}\n"
        if epaonnistuneet: vastaus += f"❌ **Ei löytynyt ({len(epaonnistuneet)}):** {', '.join(epaonnistuneet)}"
        await interaction.followup.send(vastaus)

    @app_commands.command(name="twitch_lista", description="Listaa seurannassa olevat kanavat")
    async def twitch_lista(self, interaction: discord.Interaction):
        await interaction.response.defer()
        docs = await self.bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(None)
        if not docs:
            return await interaction.followup.send("⚠️ Ei seurattavia kanavia.")
        
        kanavat = [f"• **{d['nimi']}**" for d in docs]
        embed = discord.Embed(title="Seurattavat Twitch-kanavat", description="\n".join(kanavat), color=0x9146FF)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="twitch_poista", description="Poista kanava seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_poista(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        tulos = await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()})
        if tulos.deleted_count > 0:
            await interaction.followup.send(f"✅ Kanava **{nimi}** poistettu.")
        else:
            await interaction.followup.send(f"❌ Kanavaa ei löytynyt listalta.")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
