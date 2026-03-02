import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import asyncio
import time
import json
import logging

logger = logging.getLogger("terasbot")


def laske_kesto(aloitusaika):
    if not aloitusaika:
        return "0min"
    kulunut = time.time() - aloitusaika
    t = int(kulunut // 3600)
    m = int((kulunut % 3600) // 60)
    return f"{t}h {m}min" if t > 0 else f"{m}min"


class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.twitch_token = None
        self.twitch_token_expires = 0
        self.events_session_id = None

        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")

        if not self.client_id or not self.client_secret:
            logger.error("TWITCH_CLIENT_ID tai TWITCH_CLIENT_SECRET puuttuu!")

        self.ws_task = asyncio.create_task(self.eventsub_websocket_task())
        self.kesto_loop.start()

    def cog_unload(self):
        self.ws_task.cancel()
        self.kesto_loop.cancel()

    # ================= TOKEN =================

    async def hae_twitch_token(self):
        if self.twitch_token and time.time() < self.twitch_token_expires:
            return self.twitch_token

        url = "https://id.twitch.tv/oauth2/token"
        params = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "client_credentials"
        }

        async with self.bot.session.post(url, params=params) as resp:
            if resp.status == 200:
                data = await resp.json()
                self.twitch_token = data["access_token"]
                self.twitch_token_expires = time.time() + data["expires_in"] - 60
                return self.twitch_token

        logger.error("Twitch tokenin haku epäonnistui.")
        return None

    async def hae_twitch_users(self, nimet: list):
        token = await self.hae_twitch_token()
        if not token:
            return []

        headers = {
            "Client-ID": self.client_id,
            "Authorization": f"Bearer {token}"
        }

        params = [("login", n.lower()) for n in nimet]

        async with self.bot.session.get(
            "https://api.twitch.tv/helix/users",
            headers=headers,
            params=params
        ) as r:
            if r.status == 200:
                data = await r.json()
                return data.get("data", [])

        return []

    # ================= WEBSOCKET =================

    async def eventsub_websocket_task(self, url="wss://eventsub.wss.twitch.tv/ws"):
        await self.bot.wait_until_ready()

        while not self.bot.is_closed():
            try:
                async with self.bot.session.ws_connect(url) as ws:
                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            data = json.loads(msg.data)
                            msg_type = data.get("metadata", {}).get("message_type")

                            if msg_type == "session_welcome":
                                self.events_session_id = data["payload"]["session"]["id"]
                                logger.info("Twitch WebSocket yhdistetty.")
                                await self.tilaa_kaikki_striimit()

                            elif msg_type == "session_reconnect":
                                url = data["payload"]["session"]["reconnect_url"]
                                break

                            elif msg_type == "notification":
                                await self.kasittele_eventsub_ilmoitus(
                                    data["payload"]
                                )

            except Exception as e:
                logger.error(f"WebSocket virhe: {e}")
                await asyncio.sleep(10)

    async def tilaa_striimi_tapahtumat(self, twitch_id):
        if not self.events_session_id:
            return

        token = await self.hae_twitch_token()
        if not token:
            return

        headers = {
            "Client-ID": self.client_id,
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        for tyyppi in ["stream.online", "stream.offline"]:
            payload = {
                "type": tyyppi,
                "version": "1",
                "condition": {"broadcaster_user_id": str(twitch_id)},
                "transport": {
                    "method": "websocket",
                    "session_id": self.events_session_id
                }
            }

            await self.bot.session.post(
                "https://api.twitch.tv/helix/eventsub/subscriptions",
                headers=headers,
                json=payload
            )

    async def tilaa_kaikki_striimit(self):
        docs = await self.bot.twitch_col.find({}).to_list(None)
        unique_ids = list({d["twitch_id"] for d in docs if d.get("twitch_id")})

        for t_id in unique_ids:
            await self.tilaa_striimi_tapahtumat(t_id)
            await asyncio.sleep(0.3)

    # ================= EVENT HANDLING =================

    async def kasittele_eventsub_ilmoitus(self, payload):
        event = payload["event"]
        sub_type = payload["subscription"]["type"]

        twitch_login = event["broadcaster_user_login"]
        twitch_id = event["broadcaster_user_id"]

        seuraajat = await self.bot.twitch_col.find(
            {"twitch_id": twitch_id}
        ).to_list(None)

        if not seuraajat:
            return

        if sub_type == "stream.online":
            await self.handle_stream_online(
                twitch_id, twitch_login, event, seuraajat
            )

        elif sub_type == "stream.offline":
            await self.handle_stream_offline(
                twitch_login, event, seuraajat
            )

    async def handle_stream_online(self, twitch_id, twitch_login, event, seuraajat):
        token = await self.hae_twitch_token()
        headers = {
            "Client-ID": self.client_id,
            "Authorization": f"Bearer {token}"
        }

        info = {
            "title": "Livenä!",
            "game": "Tuntematon",
            "user": event["broadcaster_user_name"],
            "url": f"https://twitch.tv/{twitch_login}",
            "img": "",
            "color": 0x9146FF
        }

        async with self.bot.session.get(
            f"https://api.twitch.tv/helix/streams?user_id={twitch_id}",
            headers=headers
        ) as r:
            if r.status == 200:
                data = await r.json()
                if data.get("data"):
                    s = data["data"][0]
                    info["title"] = s["title"]
                    info["game"] = s["game_name"]
                    info["img"] = s["thumbnail_url"].replace(
                        "{width}x{height}", "1280x720"
                    )

        for db_rivi in seuraajat:
            guild_id = db_rivi["guild_id"]
            stream_key = f"{guild_id}-twitch-{twitch_login}"

            if await self.bot.sent_alerts_col.find_one({"stream_key": stream_key}):
                continue

            conf = await self.bot.config_col.find_one(
                {"guild_id": guild_id}
            ) or {}

            guild = self.bot.get_guild(guild_id)
            if not guild:
                continue

            chan_id = conf.get("welcome_channel_id")
            chan = guild.get_channel(chan_id)

            if not chan:
                continue

            embed = discord.Embed(
                title=info["title"],
                url=info["url"],
                color=info["color"]
            )

            embed.set_author(name=f"{info['user']} on livenä!")
            embed.add_field(name="Peli", value=info["game"], inline=True)
            embed.add_field(name="Kesto", value="0min", inline=True)

            if info["img"]:
                embed.set_image(url=f"{info['img']}?t={int(time.time())}")

            role_id = conf.get("member_role_id")

            msg = await chan.send(
                content=f"<@&{role_id}>" if role_id else None,
                embed=embed
            )

            await self.bot.sent_alerts_col.update_one(
                {"stream_key": stream_key},
                {"$set": {
                    "msg_id": msg.id,
                    "channel_id": chan.id,
                    "aloitusaika": time.time()
                }},
                upsert=True
            )

    async def handle_stream_offline(self, twitch_login, event, seuraajat):
        for db_rivi in seuraajat:
            guild_id = db_rivi["guild_id"]
            stream_key = f"{guild_id}-twitch-{twitch_login}"

            ilmoitus = await self.bot.sent_alerts_col.find_one_and_delete(
                {"stream_key": stream_key}
            )

            if not ilmoitus:
                continue

            try:
                guild = self.bot.get_guild(guild_id)
                chan = guild.get_channel(ilmoitus["channel_id"])
                msg = await chan.fetch_message(ilmoitus["msg_id"])

                kesto = laske_kesto(ilmoitus.get("aloitusaika"))

                embed = msg.embeds[0]
                embed.color = discord.Color.dark_grey()
                embed.set_author(
                    name=f"{event['broadcaster_user_name']} - Striimi päättyi"
                )

                await msg.edit(
                    content=f"🏁 Striimi päättyi. Kesto: {kesto}",
                    embed=embed
                )

            except Exception as e:
                logger.error(f"Offline edit error: {e}")

    # ================= KESTO UPDATE =================

    @tasks.loop(seconds=60)
    async def kesto_loop(self):
        ilmoitukset = await self.bot.sent_alerts_col.find({}).to_list(None)

        for ilm in ilmoitukset:
            if "-twitch-" not in ilm["stream_key"]:
                continue

            try:
                guild_id = int(ilm["stream_key"].split("-")[0])
                guild = self.bot.get_guild(guild_id)
                chan = guild.get_channel(ilm["channel_id"])
                msg = await chan.fetch_message(ilm["msg_id"])

                kesto = laske_kesto(ilm.get("aloitusaika"))

                embed = msg.embeds[0]
                embed.set_field_at(1, name="Kesto", value=kesto)

                await msg.edit(
                    content=f"🔴 Livenä: {kesto}",
                    embed=embed
                )

            except Exception as e:
                logger.error(f"Kesto update error: {e}")

            await asyncio.sleep(0.4)

    @kesto_loop.before_loop
    async def before_kesto_loop(self):
        await self.bot.wait_until_ready()

    # ================= KOMENNOT =================

    @app_commands.command(name="twitch_lisaa", description="Lisää Twitch-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_lisaa(self, interaction: discord.Interaction, nimi: str):

        if not interaction.guild:
            return await interaction.response.send_message("Vain palvelimella.", ephemeral=True)

        await interaction.response.defer()

        users = await self.hae_twitch_users([nimi])
        if not users:
            return await interaction.followup.send("Käyttäjää ei löytynyt.")

        u = users[0]

        await self.bot.twitch_col.update_one(
            {"guild_id": interaction.guild.id, "twitch_id": u["id"]},
            {"$set": {
                "guild_id": interaction.guild.id,
                "twitch_id": u["id"],
                "nimi": u["login"]
            }},
            upsert=True
        )

        if self.events_session_id:
            await self.tilaa_striimi_tapahtumat(u["id"])

        await interaction.followup.send(
            f"✅ {u['display_name']} lisätty seurantaan!"
        )

    @app_commands.command(name="twitch_lista", description="Näytä seurattavat Twitch-kanavat")
    async def twitch_lista(self, interaction: discord.Interaction):

        data = await self.bot.twitch_col.find(
            {"guild_id": interaction.guild.id}
        ).to_list(None)

        if not data:
            return await interaction.response.send_message(
                "Ei seurattavia kanavia.",
                ephemeral=True
            )

        lista = "\n".join(f"• {d['nimi']}" for d in data)

        embed = discord.Embed(
            title="🎥 Seurattavat Twitch-kanavat",
            description=lista,
            color=0x9146FF
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="twitch_poista", description="Poista Twitch-kanava seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_poista(self, interaction: discord.Interaction, nimi: str):

        result = await self.bot.twitch_col.delete_one(
            {"guild_id": interaction.guild.id, "nimi": nimi.lower()}
        )

        if result.deleted_count == 0:
            return await interaction.response.send_message(
                "Kanavaa ei löytynyt.",
                ephemeral=True
            )

        await interaction.response.send_message(
            f"❌ {nimi} poistettu seurannasta."
        )

    @app_commands.command(name="twitch_nollaa", description="Poista kaikki Twitch-seurannat")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_nollaa(self, interaction: discord.Interaction):

        await self.bot.twitch_col.delete_many(
            {"guild_id": interaction.guild.id}
        )

        await interaction.response.send_message(
            "🗑 Kaikki Twitch-seurannat poistettu."
        )


async def setup(bot):
    await bot.add_cog(Twitch(bot))
