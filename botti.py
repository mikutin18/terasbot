import os
import urllib.parse
from dotenv import load_dotenv

load_dotenv()

import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
from aiohttp import web
import time
from motor.motor_asyncio import AsyncIOMotorClient
from curl_cffi.requests import AsyncSession

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
REDIRECT_URI = os.getenv("REDIRECT_URI")

TARGET_ROLE_NAME = "Striimaajat"
MAX_CHANNELS = 75

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.presences = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        
        self.session = None
        self.db_client = None
        self.twitch_token = None
        self.twitch_token_expires = 0
        self.active_streams = {}

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        self.db_client = AsyncIOMotorClient(MONGO_URL)
        db = self.db_client["terasbot_db"]
        
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        
        await self.tree.sync()
        main_loop.start()
        print(f"✅ TeräsBot on valmis ja komennot synkronoitu.")

        # --- WEB API (Dashboard) ---
        app = web.Application()

        @web.middleware
        async def cors_middleware(request, handler):
            if request.method == "OPTIONS":
                return web.Response(headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                    "Access-Control-Allow-Headers": "Content-Type, Authorization"
                })
            response = await handler(request)
            response.headers['Access-Control-Allow-Origin'] = '*'
            return response

        app.middlewares.append(cors_middleware)

        app.add_routes([
            web.get('/', self.api_etusivu),
            web.get('/api/kanavat', self.api_hae_kanavat),
            web.get('/login', self.api_login),
            web.get('/callback', self.api_callback),
            web.get('/api/dashboard', self.api_dashboard),
            web.get('/api/get_settings', self.api_get_settings),
            web.post('/api/save_settings', self.api_save_settings)
        ])
        
        runner = web.AppRunner(app)
        await runner.setup()
        
        port = int(os.getenv("PORT", 8080))
        site = web.TCPSite(runner, '0.0.0.0', port)
        await site.start()
        print(f"🌐 Web API kuuntelee portissa {port}!")

    # --- DISCORD KOMENNOT ---

    @commands.command(name="ohje")
    async def ohje(self, ctx):
        embed = discord.Embed(title="TeräsBot - Ohjeet", color=0x3498db)
        embed.add_field(name="⚙️ ASETUKSET (Admin)", value="`!aseta_kanava #kanava` - Minne ilmoitukset menevät\n`!aseta_rooli @rooli` - Ketä pingataan", inline=False)
        embed.add_field(name="💜 Twitch (Raja 75)", value="`!twitch_lisaa [nimi]`\n`!poista [nimi]`", inline=False)
        embed.add_field(name="💚 Kick (Raja 75)", value="`!kick_lisaa [nimi]`\n`!poista [nimi]`", inline=False)
        embed.add_field(name="📋 Yleiset", value="`!lista` - Näytä seurattavat", inline=False)
        await ctx.send(embed=embed)

    @commands.command(name="aseta_kanava")
    @commands.has_permissions(administrator=True)
    async def aseta_kanava(self, ctx, channel: discord.TextChannel):
        await self.config_col.update_one(
            {"guild_id": ctx.guild.id},
            {"$set": {"channel_id": channel.id}},
            upsert=True
        )
        await ctx.send(f"✅ Ilmoituskanavaksi asetettu: {channel.mention}")

    @commands.command(name="twitch_lisaa")
    async def twitch_lisaa(self, ctx, nimi: str):
        count = await self.twitch_col.count_documents({"guild_id": ctx.guild.id})
        if count >= MAX_CHANNELS:
            return await ctx.send(f"❌ Maksimimäärä ({MAX_CHANNELS}) kanavia saavutettu.")
        
        await self.twitch_col.update_one(
            {"guild_id": ctx.guild.id, "nimi": nimi.lower()},
            {"$set": {"nimi": nimi.lower(), "guild_id": ctx.guild.id}},
            upsert=True
        )
        await ctx.send(f"✅ Lisätty Twitch-kanava **{nimi}** seurantaan!")

    @commands.command(name="kick_lisaa")
    async def kick_lisaa(self, ctx, nimi: str):
        count = await self.kick_col.count_documents({"guild_id": ctx.guild.id})
        if count >= MAX_CHANNELS:
            return await ctx.send(f"❌ Maksimimäärä ({MAX_CHANNELS}) kanavia saavutettu.")

        await self.kick_col.update_one(
            {"guild_id": ctx.guild.id, "nimi": nimi.lower()},
            {"$set": {"nimi": nimi.lower(), "guild_id": ctx.guild.id}},
            upsert=True
        )
        await ctx.send(f"✅ Lisätty Kick-kanava **{nimi}** seurantaan!")

    @commands.command(name="lista")
    async def lista(self, ctx):
        t_docs = await self.twitch_col.find({"guild_id": ctx.guild.id}).to_list(length=100)
        k_docs = await self.kick_col.find({"guild_id": ctx.guild.id}).to_list(length=100)
        
        t_nimet = ", ".join([d["nimi"] for d in t_docs]) or "Ei Twitch-kanavia"
        k_nimet = ", ".join([d["nimi"] for d in k_docs]) or "Ei Kick-kanavia"
        
        await ctx.send(f"**Seurattavat Twitch:** {t_nimet}\n**Seurattavat Kick:** {k_nimet}")

    @commands.command(name="poista")
    async def poista(self, ctx, nimi: str):
        nimi = nimi.lower()
        res1 = await self.twitch_col.delete_one({"guild_id": ctx.guild.id, "nimi": nimi})
        res2 = await self.kick_col.delete_one({"guild_id": ctx.guild.id, "nimi": nimi})
        
        if res1.deleted_count > 0 or res2.deleted_count > 0:
            await ctx.send(f"🗑️ Poistettu **{nimi}** seurannasta.")
        else:
            await ctx.send(f"❓ Kanavaa **{nimi}** ei löytynyt listalta.")

    # --- WEB API HANDLERIT ---

    async def api_etusivu(self, request):
        return web.json_response({"status": "ok"})

    async def api_login(self, request):
        return_to = request.query.get("return_to", "http://127.0.0.1:5500/index.html")
        safe_redirect = urllib.parse.quote(REDIRECT_URI)
        state = urllib.parse.quote(return_to)
        auth_url = (f"https://discord.com/oauth2/authorize?client_id={CLIENT_ID}&redirect_uri={safe_redirect}"
                    f"&response_type=code&scope=identify%20guilds&state={state}")
        raise web.HTTPFound(auth_url)

    async def api_callback(self, request):
        code = request.query.get("code")
        state = request.query.get("state", "http://127.0.0.1:5500/index.html")
        return_to = urllib.parse.unquote(state)
        
        token_url = "https://discord.com/api/oauth2/token"
        data = {
            "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET,
            "grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT_URI
        }
        async with self.session.post(token_url, data=data) as resp:
            token_data = await resp.json()
        
        access_token = token_data.get("access_token")
        raise web.HTTPFound(f"{return_to}?token={access_token}")

    async def api_dashboard(self, request):
        auth_header = request.headers.get("Authorization")
        if not auth_header: return web.json_response({"error": "No token"}, status=401)
        
        token = auth_header.replace("Bearer ", "")
        headers = {"Authorization": f"Bearer {token}"}
        
        async with self.session.get("https://discord.com/api/users/@me", headers=headers) as r:
            user_info = await r.json()
        async with self.session.get("https://discord.com/api/users/@me/guilds", headers=headers) as r:
            guilds_info = await r.json()

        admin_guilds = []
        if isinstance(guilds_info, list):
            admin_guilds = [
                {"id": g["id"], "name": g["name"], "icon": g.get("icon")} 
                for g in guilds_info 
                if (int(g.get("permissions", 0)) & 0x20) == 0x20 or (int(g.get("permissions", 0)) & 0x8) == 0x8
            ]

        return web.json_response({
            "user": {"name": user_info.get('global_name') or user_info.get('username')},
            "guilds": admin_guilds
        })

    async def api_get_settings(self, request):
        guild_id = request.query.get("guild_id")
        if not guild_id: return web.json_response({"error": "No ID"}, status=400)
        
        conf = await self.config_col.find_one({"guild_id": int(guild_id)}) or {}
        return web.json_response({
            "channel_id": str(conf.get("channel_id", "")),
            "ping_role_id": str(conf.get("ping_role_id", ""))
        })

    async def api_save_settings(self, request):
        data = await request.json()
        guild_id = int(data.get("guild_id"))
        await self.config_col.update_one(
            {"guild_id": guild_id},
            {"$set": {
                "channel_id": int(data["channel_id"]) if data["channel_id"] else None,
                "ping_role_id": int(data["ping_role_id"]) if data["ping_role_id"] else None
            }}, upsert=True
        )
        return web.json_response({"status": "ok"})

    async def api_hae_kanavat(self, request):
        t_nimet = [doc["nimi"] async for doc in self.twitch_col.find({})]
        k_nimet = [doc["nimi"] async for doc in self.kick_col.find({})]
        return web.json_response({"twitch_kanavat": t_nimet, "kick_kanavat": k_nimet})

    async def close(self):
        if self.session: await self.session.close()
        if self.db_client: self.db_client.close()
        await super().close()

    async def hae_twitch_token(self):
        if self.twitch_token and time.time() < self.twitch_token_expires:
            return self.twitch_token
        url = "https://id.twitch.tv/oauth2/token"
        params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
        async with self.session.post(url, params=params) as resp:
            if resp.status == 200:
                data = await resp.json()
                self.twitch_token = data.get("access_token")
                self.twitch_token_expires = time.time() + data.get("expires_in", 3600) - 3600
                return self.twitch_token
        return None

# --- APUFUNKTIOT ---
async def tarkista_kick_api(nimi):
    url = f"https://kick.com/api/v1/channels/{nimi}"
    try:
        async with AsyncSession(impersonate="chrome110") as session:
            resp = await session.get(url)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("livestream"):
                    ls = data["livestream"]
                    return {
                        "live": True, "user": data["user"]["username"],
                        "title": ls["session_title"], "url": f"https://kick.com/{nimi}",
                        "game": ls["categories"][0]["name"] if ls["categories"] else "Kick",
                        "img": data["user"]["profile_pic"], "color": 0x53fc18
                    }
    except: pass
    return {"live": False}

bot = TerasBot()

# --- PÄÄLOOPPI ---
@tasks.loop(seconds=60)
async def main_loop():
    t_token = await bot.hae_twitch_token()
    kaikki_t_docs = await bot.twitch_col.find({}).to_list(length=None)
    kaikki_k_docs = await bot.kick_col.find({}).to_list(length=None)
    uniikit_t_nimet = list(set([d["nimi"] for d in kaikki_t_docs]))
    uniikit_k_nimet = list(set([d["nimi"] for d in kaikki_k_docs]))
    globaalisti_livessa = {} 

    if t_token and uniikit_t_nimet:
        chunks = [uniikit_t_nimet[i:i + 100] for i in range(0, len(uniikit_t_nimet), 100)]
        for chunk in chunks:
            url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in chunk])
            headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
            try:
                async with bot.session.get(url, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for s in data.get("data", []):
                            img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
                            globaalisti_livessa[f"twitch-{s['user_login'].lower()}"] = {
                                "title": s['title'], "game": s['game_name'], "url": f"https://twitch.tv/{s['user_login']}", 
                                "img": img, "user": s['user_name'], "color": 0x9146FF
                            }
            except: pass

    for knimi in uniikit_k_nimet:
        res = await tarkista_kick_api(knimi)
        if res["live"]: globaalisti_livessa[f"kick-{knimi.lower()}"] = res

    for guild in bot.guilds:
        conf = await bot.config_col.find_one({"guild_id": guild.id}) or {}
        chan_id = conf.get("channel_id")
        if not chan_id: continue
        
        chan = guild.get_channel(chan_id)
        if not chan: continue

        palvelimen_seurattavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                 [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
        
        for key in palvelimen_seurattavat:
            stream_id = f"{guild.id}-{key}"
            if key in globaalisti_livessa:
                if stream_id not in bot.active_streams:
                    info = globaalisti_livessa[key]
                    emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                    emb.set_author(name=f"{info['user']} on livenä!")
                    if info.get("img"): emb.set_image(url=info["img"])
                    
                    # Lisätään ping-rooli jos asetettu
                    content = ""
                    if conf.get("ping_role_id"):
                        content = f"<@&{conf['ping_role_id']}>"

                    msg = await chan.send(content=content, embed=emb)
                    bot.active_streams[stream_id] = msg.id
            else:
                # Striimi loppui -> poistetaan seurannasta jotta voi alkaa uudelleen
                if stream_id in bot.active_streams:
                    del bot.active_streams[stream_id]

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
