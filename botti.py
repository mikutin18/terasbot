import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
from aiohttp import web
import time
import asyncio
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from curl_cffi.requests import AsyncSession
from dotenv import load_dotenv

# --- 1. SUOSITUS: VIRHELOKITUS ---
# Lokitus auttaa diagnosoimaan ongelmia Railwayssa, kuten rate limittejä.
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

load_dotenv()

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")
PORT = int(os.getenv("PORT", 8080))

MAX_CHANNELS = 75 

def laske_kesto(aloitusaika):
    if not aloitusaika: return "0min"
    kulunut = time.time() - aloitusaika
    t = int(kulunut // 3600)
    m = int((kulunut % 3600) // 60)
    return f"{t}h {m}min" if t > 0 else f"{m}min"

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
        self.viimeisin_live_status = {}

    async def setup_hook(self):
        if self.session is None: self.session = aiohttp.ClientSession()
        if self.db_client is None: self.db_client = AsyncIOMotorClient(MONGO_URL)
        
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        await self.tree.sync()
        if not self.main_loop.is_running():
            self.main_loop.start()
            
        logger.info(f"✅ TeräsBot käynnissä portissa: {PORT}")

        app = web.Application()
        app.add_routes([web.get('/', self.api_status)])
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', PORT)
        await site.start()

    async def api_status(self, request): 
        return web.json_response({"status": "online"})

    async def hae_twitch_token(self):
        if self.twitch_token and time.time() < self.twitch_token_expires: return self.twitch_token
        try:
            url = "https://id.twitch.tv/oauth2/token"
            params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
            async with self.session.post(url, params=params) as resp:
                if resp.status == 200:
                    d = await resp.json()
                    self.twitch_token, self.twitch_token_expires = d["access_token"], time.time() + d["expires_in"] - 60
                    return self.twitch_token
        except Exception as e:
            logger.error(f"Tokenin haku epäonnistui: {e}")
            return None

    # --- 2. SUOSITUS: TWITCH KLIPPIEN HAKU ---
    async def hae_viimeisin_klippi(self, user_login):
        token = await self.hae_twitch_token()
        if not token: return None
        
        headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
        user_url = f"https://api.twitch.tv/helix/users?login={user_login}"
        
        async with self.session.get(user_url, headers=headers) as r:
            if r.status == 200:
                data = await r.json()
                if not data['data']: return None
                user_id = data['data'][0]['id']
                
                # Haetaan tuorein suosittu klippi
                clips_url = f"https://api.twitch.tv/helix/clips?broadcaster_id={user_id}&first=1"
                async with self.session.get(clips_url, headers=headers) as cr:
                    if cr.status == 200:
                        c_data = await cr.json()
                        if c_data['data']: return c_data['data'][0]['url']
        return None

    @tasks.loop(seconds=30)
    async def main_loop(self):
        try:
            await asyncio.sleep(2) # Hajautetaan kuormaa
            t_token = await self.hae_twitch_token()
            kaikki_t_docs = await self.twitch_col.find({}).to_list(length=None)
            kaikki_k_docs = await self.kick_col.find({}).to_list(length=None)
            
            nyt_livessa = {}
            uniikit_t = list(set([d["nimi"] for d in kaikki_t_docs]))
            
            if t_token and uniikit_t:
                for i in range(0, len(uniikit_t), 100):
                    chunk = uniikit_t[i:i+100]
                    url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in chunk])
                    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
                    async with self.session.get(url, headers=headers) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            for s in data.get("data", []):
                                nyt_livessa[f"twitch-{s['user_login'].lower()}"] = {
                                    "title": s['title'], "user": s['user_name'], "login": s['user_login'], "game": s['game_name'], 
                                    "url": f"https://twitch.tv/{s['user_login']}", 
                                    "img": s['thumbnail_url'].replace('{width}x{height}', '1280x720'), "color": 0x9146FF
                                }

            for knimi in list(set([d["nimi"] for d in kaikki_k_docs])):
                res = await tarkista_kick_api(knimi)
                if res.get("live"): nyt_livessa[f"kick-{knimi.lower()}"] = res
                await asyncio.sleep(0.5)

            self.viimeisin_live_status = nyt_livessa

            for guild in self.guilds:
                conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
                chan = guild.get_channel(conf.get("channel_id"))
                if not chan: continue

                seurattavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                              [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
                
                for key in seurattavat:
                    stream_id = f"{guild.id}-{key}"
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    
                    if key in nyt_livessa:
                        info = nyt_livessa[key]
                        if not ilmoitettu:
                            emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                            emb.set_author(name=f"{info['user']} on nyt livenä!")
                            emb.add_field(name="Peli", value=info.get("game", "Ei peliä"), inline=True)
                            emb.add_field(name="Kesto", value="Juuri alkanut", inline=True)
                            emb.set_image(url=info["img"])
                            msg = await chan.send(content=f"<@&{conf.get('ping_role_id')}>" if conf.get('ping_role_id') else "", embed=emb)
                            await self.sent_alerts_col.update_one({"stream_key": stream_id}, {"$set": {"msg_id": msg.id, "aloitusaika": time.time(), "user_login": info.get("login")}}, upsert=True)
                        else:
                            kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                            try:
                                msg = await chan.fetch_message(ilmoitettu["msg_id"])
                                e = msg.embeds[0]
                                e.set_field_at(1, name="Kesto", value=kesto)
                                await msg.edit(content=f"🔴 **Livenä: {kesto}**", embed=e)
                            except: pass
                    elif ilmoitettu:
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        klippi = ""
                        if "twitch-" in key:
                            url = await self.hae_viimeisin_klippi(ilmoitettu.get("user_login"))
                            if url: klippi = f"\n🎬 **Huippuhetki:** {url}"

                        try:
                            v = await chan.fetch_message(ilmoitettu["msg_id"])
                            e = v.embeds[0]
                            e.color = discord.Color.dark_grey()
                            e.set_image(url=None)
                            e.set_author(name=f"{e.author.name.split(' on ')[0]} - Lähetys päättyi.")
                            e.set_field_at(1, name="Kesto (Yhteensä)", value=kesto)
                            await v.edit(content=f"🏁 *Lähetys päättyi. Kesto: {kesto}*{klippi}", embed=e)
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})
                    await asyncio.sleep(0.1)
        except discord.errors.HTTPException as e:
            if e.status == 429: await asyncio.sleep(60)
        except Exception as e:
            logger.error(f"Virhe: {e}")

bot = TerasBot()

async def tarkista_kick_api(nimi):
    async with AsyncSession(impersonate="chrome110") as s:
        try:
            r = await s.get(f"https://kick.com/api/v1/channels/{nimi}")
            if r.status_code == 200:
                d = r.json()
                if d.get("livestream"):
                    ls = d["livestream"]
                    return {"live": True, "user": d["user"]["username"], "title": ls["session_title"], 
                            "url": f"https://kick.com/{nimi}", "game": ls["categories"][0]["name"] if ls["categories"] else "Kick", 
                            "img": d["user"]["profile_pic"], "color": 0x53fc18}
        except: pass
    return {"live": False}

@bot.tree.command(name="twitch_lista")
async def twitch_lista(interaction: discord.Interaction):
    docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(None)
    res = [f"• {d['nimi']} {'🔴 **LIVE**' if f'twitch-{d['nimi'].lower()}' in bot.viimeisin_live_status else ''}" for d in docs]
    await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description="\n".join(res) if res else "Tyhjä", color=0x9146FF))

@bot.tree.command(name="aseta_kanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Kanava: {kanava.mention}")

@bot.tree.command(name="twitch_lisaa")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Lisätty: {nimi}")

bot.run(DISCORD_TOKEN)import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
from aiohttp import web
import time
import asyncio
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from curl_cffi.requests import AsyncSession
from dotenv import load_dotenv

# --- 1. SUOSITUS: VIRHELOKITUS ---
# Lokitus auttaa diagnosoimaan ongelmia Railwayssa, kuten rate limittejä.
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

load_dotenv()

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")
PORT = int(os.getenv("PORT", 8080))

MAX_CHANNELS = 75 

def laske_kesto(aloitusaika):
    if not aloitusaika: return "0min"
    kulunut = time.time() - aloitusaika
    t = int(kulunut // 3600)
    m = int((kulunut % 3600) // 60)
    return f"{t}h {m}min" if t > 0 else f"{m}min"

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
        self.viimeisin_live_status = {}

    async def setup_hook(self):
        if self.session is None: self.session = aiohttp.ClientSession()
        if self.db_client is None: self.db_client = AsyncIOMotorClient(MONGO_URL)
        
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        await self.tree.sync()
        if not self.main_loop.is_running():
            self.main_loop.start()
            
        logger.info(f"✅ TeräsBot käynnissä portissa: {PORT}")

        app = web.Application()
        app.add_routes([web.get('/', self.api_status)])
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', PORT)
        await site.start()

    async def api_status(self, request): 
        return web.json_response({"status": "online"})

    async def hae_twitch_token(self):
        if self.twitch_token and time.time() < self.twitch_token_expires: return self.twitch_token
        try:
            url = "https://id.twitch.tv/oauth2/token"
            params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
            async with self.session.post(url, params=params) as resp:
                if resp.status == 200:
                    d = await resp.json()
                    self.twitch_token, self.twitch_token_expires = d["access_token"], time.time() + d["expires_in"] - 60
                    return self.twitch_token
        except Exception as e:
            logger.error(f"Tokenin haku epäonnistui: {e}")
            return None

    # --- 2. SUOSITUS: TWITCH KLIPPIEN HAKU ---
    async def hae_viimeisin_klippi(self, user_login):
        token = await self.hae_twitch_token()
        if not token: return None
        
        headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
        user_url = f"https://api.twitch.tv/helix/users?login={user_login}"
        
        async with self.session.get(user_url, headers=headers) as r:
            if r.status == 200:
                data = await r.json()
                if not data['data']: return None
                user_id = data['data'][0]['id']
                
                # Haetaan tuorein suosittu klippi
                clips_url = f"https://api.twitch.tv/helix/clips?broadcaster_id={user_id}&first=1"
                async with self.session.get(clips_url, headers=headers) as cr:
                    if cr.status == 200:
                        c_data = await cr.json()
                        if c_data['data']: return c_data['data'][0]['url']
        return None

    @tasks.loop(seconds=30)
    async def main_loop(self):
        try:
            await asyncio.sleep(2) # Hajautetaan kuormaa
            t_token = await self.hae_twitch_token()
            kaikki_t_docs = await self.twitch_col.find({}).to_list(length=None)
            kaikki_k_docs = await self.kick_col.find({}).to_list(length=None)
            
            nyt_livessa = {}
            uniikit_t = list(set([d["nimi"] for d in kaikki_t_docs]))
            
            if t_token and uniikit_t:
                for i in range(0, len(uniikit_t), 100):
                    chunk = uniikit_t[i:i+100]
                    url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in chunk])
                    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
                    async with self.session.get(url, headers=headers) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            for s in data.get("data", []):
                                nyt_livessa[f"twitch-{s['user_login'].lower()}"] = {
                                    "title": s['title'], "user": s['user_name'], "login": s['user_login'], "game": s['game_name'], 
                                    "url": f"https://twitch.tv/{s['user_login']}", 
                                    "img": s['thumbnail_url'].replace('{width}x{height}', '1280x720'), "color": 0x9146FF
                                }

            for knimi in list(set([d["nimi"] for d in kaikki_k_docs])):
                res = await tarkista_kick_api(knimi)
                if res.get("live"): nyt_livessa[f"kick-{knimi.lower()}"] = res
                await asyncio.sleep(0.5)

            self.viimeisin_live_status = nyt_livessa

            for guild in self.guilds:
                conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
                chan = guild.get_channel(conf.get("channel_id"))
                if not chan: continue

                seurattavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                              [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
                
                for key in seurattavat:
                    stream_id = f"{guild.id}-{key}"
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    
                    if key in nyt_livessa:
                        info = nyt_livessa[key]
                        if not ilmoitettu:
                            emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                            emb.set_author(name=f"{info['user']} on nyt livenä!")
                            emb.add_field(name="Peli", value=info.get("game", "Ei peliä"), inline=True)
                            emb.add_field(name="Kesto", value="Juuri alkanut", inline=True)
                            emb.set_image(url=info["img"])
                            msg = await chan.send(content=f"<@&{conf.get('ping_role_id')}>" if conf.get('ping_role_id') else "", embed=emb)
                            await self.sent_alerts_col.update_one({"stream_key": stream_id}, {"$set": {"msg_id": msg.id, "aloitusaika": time.time(), "user_login": info.get("login")}}, upsert=True)
                        else:
                            kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                            try:
                                msg = await chan.fetch_message(ilmoitettu["msg_id"])
                                e = msg.embeds[0]
                                e.set_field_at(1, name="Kesto", value=kesto)
                                await msg.edit(content=f"🔴 **Livenä: {kesto}**", embed=e)
                            except: pass
                    elif ilmoitettu:
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        klippi = ""
                        if "twitch-" in key:
                            url = await self.hae_viimeisin_klippi(ilmoitettu.get("user_login"))
                            if url: klippi = f"\n🎬 **Huippuhetki:** {url}"

                        try:
                            v = await chan.fetch_message(ilmoitettu["msg_id"])
                            e = v.embeds[0]
                            e.color = discord.Color.dark_grey()
                            e.set_image(url=None)
                            e.set_author(name=f"{e.author.name.split(' on ')[0]} - Lähetys päättyi.")
                            e.set_field_at(1, name="Kesto (Yhteensä)", value=kesto)
                            await v.edit(content=f"🏁 *Lähetys päättyi. Kesto: {kesto}*{klippi}", embed=e)
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})
                    await asyncio.sleep(0.1)
        except discord.errors.HTTPException as e:
            if e.status == 429: await asyncio.sleep(60)
        except Exception as e:
            logger.error(f"Virhe: {e}")

bot = TerasBot()

async def tarkista_kick_api(nimi):
    async with AsyncSession(impersonate="chrome110") as s:
        try:
            r = await s.get(f"https://kick.com/api/v1/channels/{nimi}")
            if r.status_code == 200:
                d = r.json()
                if d.get("livestream"):
                    ls = d["livestream"]
                    return {"live": True, "user": d["user"]["username"], "title": ls["session_title"], 
                            "url": f"https://kick.com/{nimi}", "game": ls["categories"][0]["name"] if ls["categories"] else "Kick", 
                            "img": d["user"]["profile_pic"], "color": 0x53fc18}
        except: pass
    return {"live": False}

@bot.tree.command(name="twitch_lista")
async def twitch_lista(interaction: discord.Interaction):
    docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(None)
    res = [f"• {d['nimi']} {'🔴 **LIVE**' if f'twitch-{d['nimi'].lower()}' in bot.viimeisin_live_status else ''}" for d in docs]
    await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description="\n".join(res) if res else "Tyhjä", color=0x9146FF))

@bot.tree.command(name="aseta_kanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Kanava: {kanava.mention}")

@bot.tree.command(name="twitch_lisaa")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Lisätty: {nimi}")

bot.run(DISCORD_TOKEN)import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
from aiohttp import web
import time
import asyncio
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from curl_cffi.requests import AsyncSession
from dotenv import load_dotenv

# --- 1. SUOSITUS: VIRHELOKITUS ---
# Tämä auttaa näkemään Railwayssa tarkalleen, jos jokin menee vikaan.
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('terasbot')

load_dotenv()

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")
PORT = int(os.getenv("PORT", 8080))

def laske_kesto(aloitusaika):
    if not aloitusaika: return "0min"
    kulunut = time.time() - aloitusaika
    t = int(kulunut // 3600)
    m = int((kulunut % 3600) // 60)
    return f"{t}h {m}min" if t > 0 else f"{m}min"

class TerasBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.session = None
        self.db_client = None
        self.twitch_token = None
        self.twitch_token_expires = 0
        self.viimeisin_live_status = {}

    async def setup_hook(self):
        if not self.session: self.session = aiohttp.ClientSession()
        if not self.db_client: self.db_client = AsyncIOMotorClient(MONGO_URL)
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        await self.tree.sync()
        if not self.main_loop.is_running(): self.main_loop.start()

        app = web.Application()
        app.add_routes([web.get('/', lambda r: web.json_response({"status":"ok"}))])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', PORT).start()

    async def hae_twitch_token(self):
        if self.twitch_token and time.time() < self.twitch_token_expires: return self.twitch_token
        try:
            url = "https://id.twitch.tv/oauth2/token"
            params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
            async with self.session.post(url, params=params) as resp:
                if resp.status == 200:
                    d = await resp.json()
                    self.twitch_token, self.twitch_token_expires = d["access_token"], time.time() + d["expires_in"] - 60
                    return self.twitch_token
        except Exception as e:
            logger.error(f"Tokenin haku epäonnistui: {e}")
            return None

    # --- 2. SUOSITUS: TWITCH KLIPPIEN HAKU ---
    async def hae_parhaat_palat(self, user_login):
        token = await self.hae_twitch_token()
        if not token: return None
        
        # Haetaan kanavan ID ensin
        user_url = f"https://api.twitch.tv/helix/users?login={user_login}"
        headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"}
        
        async with self.session.get(user_url, headers=headers) as r:
            if r.status == 200:
                user_data = await r.json()
                if not user_data['data']: return None
                user_id = user_data['data'][0]['id']
                
                # Haetaan viimeisimmät suositut klipit
                clips_url = f"https://api.twitch.tv/helix/clips?broadcaster_id={user_id}&first=1"
                async with self.session.get(clips_url, headers=headers) as cr:
                    if cr.status == 200:
                        clips_data = await cr.json()
                        if clips_data['data']:
                            return clips_data['data'][0]['url']
        return None

    @tasks.loop(seconds=30)
    async def main_loop(self):
        try:
            t_token = await self.hae_twitch_token()
            t_docs = await self.twitch_col.find({}).to_list(None)
            k_docs = await self.kick_col.find({}).to_list(None)
            
            nyt_livessa = {}
            uniikit_t = list(set([d["nimi"] for d in t_docs]))
            if t_token and uniikit_t:
                for i in range(0, len(uniikit_t), 100):
                    url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in uniikit_t[i:i+100]])
                    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
                    async with self.session.get(url, headers=headers) as r:
                        if r.status == 200:
                            for s in (await r.json()).get("data", []):
                                user_key = f"twitch-{s['user_login'].lower()}"
                                nyt_livessa[user_key] = {
                                    "title": s['title'], "user": s['user_name'], "login": s['user_login'], "game": s['game_name'], 
                                    "url": f"https://twitch.tv/{s['user_login']}", 
                                    "img": s['thumbnail_url'].replace('{width}x{height}', '1280x720'), "color": 0x9146FF
                                }

            for knimi in list(set([d["nimi"] for d in k_docs])):
                res = await tarkista_kick_api(knimi)
                if res.get("live"): nyt_livessa[f"kick-{knimi.lower()}"] = res
                await asyncio.sleep(0.5)

            self.viimeisin_live_status = nyt_livessa

            for guild in self.guilds:
                conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
                chan = guild.get_channel(conf.get("channel_id"))
                if not chan: continue

                seurattavat = [f"twitch-{d['nimi']}" for d in t_docs if d["guild_id"] == guild.id] + \
                              [f"kick-{d['nimi']}" for d in k_docs if d["guild_id"] == guild.id]
                
                for key in seurattavat:
                    stream_id = f"{guild.id}-{key}"
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    
                    if key in nyt_livessa:
                        info = nyt_livessa[key]
                        if not ilmoitettu:
                            emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                            emb.set_author(name=f"{info['user']} on nyt livenä!")
                            emb.add_field(name="Peli", value=info.get("game", "Ei peliä"), inline=True)
                            emb.add_field(name="Kesto", value="Juuri alkanut", inline=True)
                            emb.set_image(url=info["img"])
                            
                            ping = f"<@&{conf.get('ping_role_id')}>" if conf.get('ping_role_id') else ""
                            msg = await chan.send(content=ping, embed=emb)
                            await self.sent_alerts_col.update_one({"stream_key": stream_id}, {"$set": {"msg_id": msg.id, "aloitusaika": time.time(), "user_login": info.get("login")}}, upsert=True)
                        else:
                            kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                            try:
                                msg = await chan.fetch_message(ilmoitettu["msg_id"])
                                e = msg.embeds[0]
                                e.set_field_at(1, name="Kesto", value=kesto)
                                await msg.edit(content=f"🔴 **Livenä: {kesto}**", embed=e)
                            except: pass
                    elif ilmoitettu:
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        
                        # Haetaan klippi jos kyseessä oli Twitch
                        klippi_teksti = ""
                        if "twitch-" in key:
                            klippi_url = await self.hae_parhaat_palat(ilmoitettu.get("user_login"))
                            if klippi_url: klippi_teksti = f"\n🎬 **Katso huippuhetki:** {klippi_url}"

                        try:
                            v = await chan.fetch_message(ilmoitettu["msg_id"])
                            e = v.embeds[0]
                            e.color = discord.Color.dark_grey()
                            e.set_image(url=None)
                            e.set_author(name=f"{e.author.name.split(' on ')[0]} - Lähetys päättyi.")
                            e.set_field_at(1, name="Kesto (Yhteensä)", value=kesto)
                            await v.edit(content=f"🏁 *Striimi päättyi. Kesto: {kesto}*{klippi_teksti}", embed=e)
                        except Exception as e:
                            logger.error(f"Viestin muokkaus epäonnistui: {e}")
                            
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})
                    await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Kriittinen virhe main_loopissa: {e}")

bot = TerasBot()

# --- MUUT KOMENNOT JA KICK-API (pysyvät ennallaan) ---

async def tarkista_kick_api(nimi):
    async with AsyncSession(impersonate="chrome110") as s:
        try:
            r = await s.get(f"https://kick.com/api/v1/channels/{nimi}")
            if r.status_code == 200:
                d = r.json()
                if d.get("livestream"):
                    ls = d["livestream"]
                    return {"live": True, "user": d["user"]["username"], "title": ls["session_title"], 
                            "url": f"https://kick.com/{nimi}", "game": ls["categories"][0]["name"] if ls["categories"] else "Kick", 
                            "img": d["user"]["profile_pic"], "color": 0x53fc18}
        except: pass
    return {"live": False}

@bot.tree.command(name="aseta_kanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Ilmoituskanava asetettu: {kanava.mention}")

@bot.tree.command(name="twitch_lisaa")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Seurataan Twitch-kanavaa: {nimi}")

@bot.tree.command(name="kick_lisaa")
@app_commands.checks.has_permissions(administrator=True)
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    await bot.kick_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Seurataan Kick-kanavaa: {nimi}")

bot.run(DISCORD_TOKEN)


