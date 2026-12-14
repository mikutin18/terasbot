# -*- coding: utf-8 -*-
import datetime
import os
from typing import Optional
import aiohttp
from aiohttp import web
import discord
from discord import app_commands
from discord.ext import commands, tasks
from groq import Groq
import pytz


class Striimit(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.groq_key = os.getenv("GROQ_API_KEY")
        self.access_token: Optional[str] = None
        self.session: Optional[aiohttp.ClientSession] = None

        self.groq_client = Groq(api_key=self.groq_key) if self.groq_key else None
        self.tz = pytz.timezone("Europe/Helsinki")

        self.redirect_uri = os.getenv(
            "TWITCH_REDIRECT_URI",
            "https://terasbot-twitch.duckdns.org/auth/twitch/callback",
        )
        self.web_runner = None

        self.twitch_loop.start()
        self.kick_loop.start()
        self.bot.loop.create_task(self.start_web_server())

    async def generate_groq_announcement(self, username: str, game: str, title: str) -> str:
        if not self.groq_client:
            return ""

        prompt = (
            f"Kirjoita todella hauska, sarkastinen tai humoristinen Discord-ilmoitus"
            f" (enintään 2-3 virkettä), kun striimaaja {username} aloitti juuri"
            f" lähetyksen pelissä {game} otsikolla '{title}'. Käytä suomen kieltä,"
            f" meemihenkistä huumoria, Twitch-slangia ja sopivasti emojeja. Älä ole"
            f" liian virallinen, vaan revittele hauskasti otsikon ja pelin pohjalta!"
        )

        try:
            completion = self.groq_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=150,
            )
            return completion.choices[0].message.content.strip()
        except Exception as e:
            print(f"Groq virhe ilmoituksen generoinnissa: {e}")
            return ""

    async def start_web_server(self):
        app = web.Application()
        app.router.add_get("/auth/twitch/callback", self.twitch_callback)
        self.web_runner = web.AppRunner(app)
        await self.web_runner.setup()

        site = web.TCPSite(self.web_runner, "0.0.0.0", 5000)
        try:
            await site.start()
        except Exception:
            pass

    async def ensure_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session

    async def close_session(self):
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None

    def cog_unload(self):
        self.twitch_loop.cancel()
        self.kick_loop.cancel()
        if self.web_runner:
            self.bot.loop.create_task(self.web_runner.cleanup())
        if self.session and not self.session.closed:
            self.bot.loop.create_task(self.close_session())

    async def hae_dynaaminen_token(self, session: aiohttp.ClientSession) -> Optional[str]:
        if not self.client_id or not self.client_secret:
            return None
        auth_url = "https://id.twitch.tv/oauth2/token"
        payload = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "client_credentials",
        }
        try:
            async with session.post(auth_url, data=payload) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("access_token")
                else:
                    print(f"❌ Twitch tokenin dynaaminen haku epäonnistui, status: {resp.status}")
                    return None
        except Exception as e:
            print(f"❌ Virhe Twitch tokenin haussa: {e}")
            return None

    @tasks.loop(seconds=30)
    async def twitch_loop(self):
        await self.bot.wait_until_ready()
        if not self.client_id or not self.client_secret:
            return

        session = await self.ensure_session()

        if not self.access_token:
            self.access_token = await self.hae_dynaaminen_token(session)
            if not self.access_token:
                return

        headers = {
            "Client-ID": self.client_id,
            "Authorization": f"Bearer {self.access_token}",
        }

        async for config in self.bot.config_col.find(
            {"twitch_users": {"$exists": True, "$not": {"$size": 0}}}
        ):
            guild_id = int(config.get("guild_id"))

            users_map = config.get("twitch_users_map", {})
            target_words = config.get("target_words", ["nordicia", "ets2"])
            live_status_dict = config.get("live_status", {})
            custom_message = config.get(
                "custom_message", "Hei kaikki! @everyone, **{username}** on nyt livessä!"
            )

            guild = self.bot.get_guild(guild_id)
            if not guild:
                try:
                    guild = await self.bot.fetch_guild(guild_id)
                except discord.HTTPException:
                    continue

            db_other_channel = config.get("twitch_channel")
            db_main_channel = config.get("main_twitch_channel")
            main_streamer_id = config.get("main_streamer_id")

            if not users_map:
                old_users = config.get("twitch_users", [])
                if not old_users:
                    continue
                users_map = {u: None for u in old_users}

            usernames = list(users_map.keys())
            for i in range(0, len(usernames), 100):
                chunk = usernames[i : i + 100]
                query_params = "".join([f"user_login={u}&" for u in chunk])
                url = f"https://api.twitch.tv/helix/streams?{query_params}"

                async with session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        self.access_token = await self.hae_dynaaminen_token(session)
                        if not self.access_token:
                            break
                        headers["Authorization"] = f"Bearer {self.access_token}"
                        continue
                    elif resp.status == 200:
                        data = await resp.json()
                        live_streams = {
                            stream["user_login"].lower(): stream
                            for stream in data.get("data", [])
                        }

                        for username in chunk:
                            is_live = username in live_streams
                            was_live = live_status_dict.get(username, False)
                            discord_id = users_map.get(username)

                            member = None
                            if discord_id:
                                member = guild.get_member(int(discord_id))
                                if not member:
                                    try:
                                        member = await guild.fetch_member(int(discord_id))
                                    except discord.HTTPException:
                                        pass

                            is_main_streamer = discord_id and str(discord_id) == str(
                                main_streamer_id
                            )

                            if is_live and not was_live:
                                stream_info = live_streams[username]
                                twitch_user_id = stream_info.get("user_id")
                                title = stream_info.get("title", "Ei otsikkoa")
                                game = stream_info.get("game_name", "Ei peliä")
                                viewer_count = stream_info.get("viewer_count", 0)
                                thumbnail = (
                                    stream_info.get("thumbnail_url", "")
                                    .replace("{width}", "1280")
                                    .replace("{height}", "720")
                                )
                                started_at = datetime.datetime.now(self.tz)

                                title_lower = title.lower()
                                detected_words = [
                                    word for word in target_words if word in title_lower
                                ]
                                matched_keyword = detected_words[0] if detected_words else None
                                special_text = (
                                    f" | Teema: **{matched_keyword.upper()}**"
                                    if matched_keyword
                                    else ""
                                )

                                target_channel_id = None
                                if is_main_streamer:
                                    target_channel_id = (
                                        int(db_main_channel)
                                        if db_main_channel
                                        else (int(db_other_channel) if db_other_channel else None)
                                    )
                                else:
                                    target_channel_id = (
                                        int(db_other_channel)
                                        if db_other_channel
                                        else (int(db_main_channel) if db_main_channel else None)
                                    )

                                kanava = None
                                if target_channel_id:
                                    kanava = guild.get_channel(target_channel_id)
                                    if not kanava:
                                        try:
                                            kanava = await self.bot.fetch_channel(target_channel_id)
                                        except discord.HTTPException:
                                            kanava = None

                                if kanava:
                                    ai_hype = await self.generate_groq_announcement(
                                        username, game, title
                                    )

                                    embed = discord.Embed(
                                        title=(
                                            f"[LIVE] {username} aloitti"
                                            f" Twitch-striimin!{special_text}"
                                        ),
                                        url=f"https://twitch.tv/{username}",
                                        description=(
                                            f"{ai_hype}\n\n**{title}**"
                                            if ai_hype
                                            else f"**{title}**"
                                        ),
                                        color=0x9146FF,
                                        timestamp=discord.utils.utcnow(),
                                    )
                                    embed.add_field(
                                        name="Peli / Kategoria", value=game, inline=True
                                    )
                                    embed.add_field(
                                        name="Katsojia", value=str(viewer_count), inline=True
                                    )
                                    if matched_keyword:
                                        embed.add_field(
                                            name="Havaittu avainsana",
                                            value=matched_keyword,
                                            inline=True,
                                        )
                                    if thumbnail:
                                        embed.set_image(url=thumbnail)
                                    embed.set_footer(text="TerasBot | Twitch Live (Groq AI)")

                                    if is_main_streamer:
                                        formatted_msg = custom_message.format(username=username)
                                    else:
                                        base_msg = (
                                            custom_message.replace("@everyone,", "")
                                            .replace("@everyone", "")
                                            .strip()
                                        )
                                        formatted_msg = base_msg.format(username=username)

                                    sent_message = await kanava.send(
                                        content=formatted_msg, embed=embed
                                    )

                                    live_status_dict[username] = {
                                        "is_live": True,
                                        "started_at": started_at.isoformat(),
                                        "peak_viewers": viewer_count,
                                        "game": game,
                                        "message_id": sent_message.id,
                                        "channel_id": target_channel_id,
                                        "twitch_user_id": twitch_user_id,
                                    }

                            elif is_live and was_live:
                                stream_info = live_streams[username]
                                current_viewers = stream_info.get("viewer_count", 0)
                                if isinstance(live_status_dict.get(username), dict):
                                    if (
                                        current_viewers
                                        > live_status_dict[username].get("peak_viewers", 0)
                                    ):
                                        live_status_dict[username]["peak_viewers"] = current_viewers

                            elif not is_live and was_live:
                                stream_data = live_status_dict.get(username)
                                duration_text = "Tuntematon kesto"
                                peak_viewers = 0
                                message_id = None
                                twitch_user_id = None

                                fallback_chan = (
                                    db_main_channel if is_main_streamer else db_other_channel
                                )
                                saved_channel_id = fallback_chan

                                if isinstance(stream_data, dict):
                                    peak_viewers = stream_data.get("peak_viewers", 0)
                                    message_id = stream_data.get("message_id")
                                    saved_channel_id = stream_data.get(
                                        "channel_id", fallback_chan
                                    )
                                    twitch_user_id = stream_data.get("twitch_user_id")
                                    start_iso = stream_data.get("started_at")
                                    if start_iso:
                                        start_time = datetime.datetime.fromisoformat(start_iso)
                                        now_time = datetime.datetime.now(self.tz)
                                        diff = now_time - start_time
                                        hours, remainder = divmod(int(diff.total_seconds()), 3600)
                                        minutes = remainder // 60
                                        duration_text = f"{hours}h {minutes}min"

                                vod_url = (
                                    f"https://twitch.tv/{username}/videos?filter=archives&sort=time"
                                )
                                if twitch_user_id:
                                    video_api_url = f"https://api.twitch.tv/helix/videos?user_id={twitch_user_id}&type=archive&first=1"
                                    try:
                                        async with session.get(
                                            video_api_url, headers=headers
                                        ) as v_resp:
                                            if v_resp.status == 200:
                                                v_data = await v_resp.json()
                                                videos = v_data.get("data", [])
                                                if videos:
                                                    vod_url = videos[0].get("url", vod_url)
                                    except Exception:
                                        pass

                                kanava = (
                                    guild.get_channel(int(saved_channel_id))
                                    if saved_channel_id
                                    else None
                                )
                                if kanava:
                                    summary_embed = discord.Embed(
                                        title=f"[LOPETETTU] {username} lopetti Twitch-striiminsä",
                                        url=vod_url,
                                        description=(
                                            "Kiitos kaikille katsojille! Lähetys on päättynyt.\n\n🎥"
                                            f" **[Katso tallenne (VOD) tästä!]({vod_url})**"
                                        ),
                                        color=0x9146FF,
                                        timestamp=discord.utils.utcnow(),
                                    )
                                    summary_embed.add_field(
                                        name="Kesto", value=duration_text, inline=True
                                    )
                                    summary_embed.add_field(
                                        name="Katsojahuippu", value=str(peak_viewers), inline=True
                                    )
                                    summary_embed.set_footer(
                                        text="TerasBot | Twitch Yhteenveto"
                                    )

                                    if message_id:
                                        try:
                                            old_message = await kanava.fetch_message(message_id)
                                            await old_message.edit(
                                                content=f"**{username}** lopetti striiminsä.",
                                                embed=summary_embed,
                                            )
                                        except discord.HTTPException:
                                            try:
                                                await kanava.send(embed=summary_embed)
                                            except discord.HTTPException:
                                                pass
                                    else:
                                        try:
                                            await kanava.send(embed=summary_embed)
                                        except discord.HTTPException:
                                            pass

                                await self.bot.config_col.update_one(
                                    {"guild_id": str(guild_id)},
                                    {
                                        "$inc": {
                                            f"stream_stats.{username}.total_streams": 1
                                        },
                                        "$push": {
                                            f"stream_stats.{username}.history": {
                                                "ended_at": datetime.datetime.now(
                                                    self.tz
                                                ).isoformat(),
                                                "duration": duration_text,
                                                "peak_viewers": peak_viewers,
                                            }
                                        },
                                    },
                                )

                                live_status_dict[username] = False

                        await self.bot.config_col.update_one(
                            {"guild_id": str(guild_id)},
                            {"$set": {"live_status": live_status_dict}},
                        )

    @tasks.loop(minutes=2)
    async def kick_loop(self):
        pass

    @app_commands.command(
        name="streamer", description="Hanki linkki Twitch-tilin yhdistämiseen."
    )
    async def streamer_cmd(self, interaction: discord.Interaction):
        if not interaction.guild:
            return

        auth_url = (
            f"https://id.twitch.tv/oauth2/authorize?client_id={self.client_id}"
            f"&redirect_uri={self.redirect_uri}&response_type=code"
            f"&force_verify=true&scope="
        )

        embed = discord.Embed(
            title="STREAMER-REKISTERÖINTI",
            description=(
                "Haluatko ilmoittaa automaattisesti kun menet liveen?\n\n"
                f"**[Klikkaa tästä kirjautuaksesi"
                f" Twitchillä]({auth_url}&state={interaction.guild.id}_{interaction.user.id})**\n\n"
                "*Sinun täytyy kirjautua omalla Twitch-tililläsi!*"
            ),
            color=0x9146FF,
        )

        try:
            await interaction.user.send(embed=embed)
            await interaction.response.send_message(
                "Lähetin sinulle rekisteröintilinkin yksityisviestillä!", ephemeral=True
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "En voinut lähettää sinulle yksityisviestiä. Varmista, että DM:t ovat auki!",
                ephemeral=True,
            )

    @app_commands.command(
        name="poisstreamer", description="Poista oma Twitch-rekisteröintisi."
    )
    async def poisstreamer_cmd(self, interaction: discord.Interaction):
        if not interaction.guild:
            return
        await interaction.response.defer(ephemeral=True)

        config = await self.bot.config_col.find_one(
            {"guild_id": str(interaction.guild.id)}
        )
        if not config:
            return await interaction.followup.send(
                "Ei aktiivisia rekisteröintejä tällä palvelimella.", ephemeral=True
            )

        users_map = config.get("twitch_users_map", {})
        target_discord_id = str(interaction.user.id)

        found_username = None
        for uname, d_id in users_map.items():
            if str(d_id) == target_discord_id:
                found_username = uname
                break

        if not found_username:
            return await interaction.followup.send(
                "Sinua ei ole rekisteröity Twitch-seurantaan!", ephemeral=True
            )

        await self.bot.config_col.update_one(
            {"guild_id": str(interaction.guild.id)},
            {
                "$unset": {f"twitch_users_map.{found_username}": ""},
                "$pull": {"twitch_users": found_username},
            },
        )

        await interaction.followup.send(
            f"Twitch-tili **{found_username}** on poistettu seurannasta!",
            ephemeral=True,
        )

    @app_commands.command(
        name="synkronoi_striimaajat",
        description=(
            "Lisää automaattisesti kaikki tietyn roolin omaavat jäsenet Twitch-seurantaan."
        ),
    )
    @app_commands.describe(
        rooli="Mikä rooli määritetään striimaajaksi?",
        kanava=(
            "Mille kanavalle tämän ryhmän ilmoitukset ohjataan (esim. #mainostukset tai #live-ilmoitukset)"
        ),
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def synkronoi_striimaajat(
        self,
        interaction: discord.Interaction,
        rooli: discord.Role,
        kanava: discord.TextChannel,
    ):
        if not interaction.guild or not hasattr(self.bot, "config_col"):
            return await interaction.response.send_message(
                "❌ Tietokantaa ei löydy.", ephemeral=True
            )

        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        laskuri = 0

        for member in guild.members:
            if rooli in member.roles and not member.bot:
                twitch_username = (member.nick or member.name).lower().strip()
                if not twitch_username:
                    continue

                await self.bot.config_col.update_one(
                    {"guild_id": str(guild.id)},
                    {
                        "$set": {
                            f"twitch_users_map.{twitch_username}": str(member.id)
                        },
                        "$addToSet": {"twitch_users": twitch_username},
                    },
                    upsert=True,
                )
                laskuri += 1

        await interaction.followup.send(
            f"✅ Synkronointi valmis! Roolilla **{rooli.name}** löytyi **{laskuri}** käyttäjää ja heidät lisättiin seurantaan.",
            ephemeral=True,
        )

    @app_commands.command(
        name="striimi_ohjeet",
        description=(
            "Lähettää viralliset ohjeet Twitch-rekkautumiseen tälle kanavalle."
        ),
    )
    @app_commands.default_permissions(administrator=True)
    async def stream_instructions(self, interaction: discord.Interaction):
        if not interaction.guild:
            return

        embed_public = discord.Embed(
            title="📺 STREAMER-REKISTERÖINTI",
            description=(
                "Haluatko ilmoittaa automaattisesti kun menet liveen? 🎮✨\n\n"
                "**NÄIN REKISTERÖIDYT — VAIN 2 ASKELTA:**\n\n"
                "**Askel 1** — Kirjoita komento:\n`/streamer`\n\n"
                "**Askel 2** — Botti lähettää sinulle **yksityisviestin** linkin kanssa.\n"
                "• Avaa linkki\n"
                "• Klikkaa **\"Kirjaudu Twitchillä\"**\n"
                "• Kirjaudu omalla Twitch-tililläsi\n\n"
                "✅ Sen jälkeen olet automaattisessa seurannassa!\n"
                "📢 Kun menet liveen, ilmoitus tulee määritetylle kanavalle!\n\n"
                "**MUUTA:**\n"
                "❌ Poista rekisteröinti komennolla: `/poisstreamer`\n"
                "⚠️ *Sinun täytyy kirjautua **omalla** Twitch-tililläsi — muuten se ei toimi!*"
            ),
            color=0x9146FF,
        )
        embed_public.set_footer(text="TerasBot | Ohjeet")

        embed_admin = discord.Embed(
            title=" YLLÄPIDON ASETUKSET",
            description=(
                "*(Tämä viesti näkyy vain sinulle)*\n\n"
                "**Päästriimaajan ilmoitukset (Tägää @everyone):**\n"
                "1️⃣ Päästriimaaja rekisteröityy normaalisti ohjeilla (`/streamer`).\n"
                "2️⃣ Määritä päästriimaaja: `/striimi_paastriimaaja`\n"
                "3️⃣ Aseta pääkanava: `/striimi_paakanava`\n\n"
                "**Muiden jäsenten ilmoitukset (Ilman tägejä):**\n"
                "• Aseta kanava: `/striimi_kanava`\n\n"
                "**Uusien rekisteröintien lokikanava:**\n"
                "• Aseta kanava: `/striimi_logit`"
            ),
            color=0x2b2d31,
        )
        embed_admin.set_footer(text="Vain ylläpidolle")

        await interaction.channel.send(embed=embed_public)
        await interaction.response.send_message(
            embed=embed_admin, ephemeral=True
        )

    async def twitch_callback(self, request):
        code = request.query.get("code")
        state = request.query.get("state")

        if not code or not state:
            return web.Response(
                text="Virhe kirjautumisessa: puuttuvia tietoja.", status=400
            )

        guild_id_str, user_id_str = state.split("_")
        guild_id = int(guild_id_str)
        user_id = int(user_id_str)

        async with aiohttp.ClientSession() as session:
            token_url = "https://id.twitch.tv/oauth2/token"
            payload = {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": self.redirect_uri,
            }
            async with session.post(token_url, data=payload) as resp:
                if resp.status != 200:
                    return web.Response(
                        text=(
                            "Virhe Twitch-tunnistautumisessa (Token exchange failed)."
                        ),
                        status=400,
                    )
                token_data = await resp.json()
                access_token = token_data.get("access_token")

            headers = {
                "Client-ID": self.client_id,
                "Authorization": f"Bearer {access_token}",
            }
            async with session.get(
                "https://api.twitch.tv/helix/users", headers=headers
            ) as resp:
                if resp.status != 200:
                    return web.Response(
                        text="Virhe Twitch-tietojen haussa.", status=400
                    )
                user_data = (await resp.json()).get("data", [])[0]
                twitch_username = user_data["login"].lower()

        guild = self.bot.get_guild(guild_id)
        if guild:
            member = guild.get_member(user_id)
            if member:
                await self.bot.config_col.update_one(
                    {"guild_id": str(guild_id)},
                    {
                        "$set": {
                            f"twitch_users_map.{twitch_username}": str(member.id)
                        },
                        "$addToSet": {"twitch_users": twitch_username},
                    },
                    upsert=True,
                )

                config = await self.bot.config_col.find_one(
                    {"guild_id": str(guild_id)}
                )
                log_channel_id = config.get("log_channel_id") if config else None

                if log_channel_id:
                    log_channel = guild.get_channel(int(log_channel_id))
                    if log_channel:
                        try:
                            await log_channel.send(
                                f"🔔 **Uusi striimaaja rekisteröitynyt!**\n"
                                f"• Discord: {member.mention} (`{member.name}`)\n"
                                f"• Twitch: [{twitch_username}](https://twitch.tv/{twitch_username})"
                            )
                        except discord.HTTPException:
                            pass

        return web.Response(
            text=(
                "<h1>Rekisteröinti onnistui!</h1>"
                "<p>Voit sulkea tämän ikkunan ja palata Discordiin. "
                "Twitch-tilisi on nyt yhdistetty ja ilmoitukset ohjataan palvelimen kanavalle!</p>"
            ),
            content_type="text/html",
        )

    @app_commands.command(
        name="striimi_logit",
        description=(
            "Aseta kanava, jonne lähetetään ilmoitukset uusista striimaajien rekisteröinneistä."
        ),
    )
    @app_commands.default_permissions(administrator=True)
    async def stream_log_channel(
        self, interaction: discord.Interaction, kanava: discord.TextChannel
    ):
        if not interaction.guild or not hasattr(self.bot, "config_col"):
            return await interaction.response.send_message(
                "❌ Tietokantaa ei löydy.", ephemeral=True
            )

        await self.bot.config_col.update_one(
            {"guild_id": str(interaction.guild.id)},
            {"$set": {"log_channel_id": str(kanava.id)}},
            upsert=True,
        )
        await interaction.response.send_message(
            f"✅ Lokikanava asetettu kanavalle: {kanava.mention}", ephemeral=True
        )

    @app_commands.command(
        name="striimit_lista",
        description="Näytä lista kaikista seurannassa olevista striimaajista"
    )
    async def striimit_lista(self, interaction: discord.Interaction):
        if not interaction.guild or not hasattr(self.bot, "config_col"):
            return await interaction.response.send_message("❌ Tietokantaa ei löydy.", ephemeral=True)

        config = await self.bot.config_col.find_one({"guild_id": str(interaction.guild.id)})
        if not config:
            return await interaction.response.send_message("ℹ️ Seurannassa ei ole vielä yhtään striimaajaa.", ephemeral=True)

        users_map = config.get("twitch_users_map", {})
        if not users_map:
            return await interaction.response.send_message("ℹ️ Seurannassa ei ole vielä yhtään striimaajaa.", ephemeral=True)

        teksti = "📺 **Seurannassa olevat striimaajat / käyttäjät:**\n\n"
        for twitch_uname, discord_id in users_map.items():
            if discord_id:
                teksti += f"• **{twitch_uname}** (Discord: <@{discord_id}>)\n"
            else:
                teksti += f"• **{twitch_uname}**\n"

        if len(teksti) > 2000:
            teksti = teksti[:1990] + "\n..."

        await interaction.response.send_message(teksti, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Striimit(bot))