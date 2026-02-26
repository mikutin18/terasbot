import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
from aiohttp import web
import time
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from curl_cffi.requests import AsyncSession
from dotenv import load_dotenv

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
    tunnit = int(kulunut // 3600)
    minuutit = int((kulunut % 3600) // 60)
    if tunnit > 0:
        return f"{tunnit}h {minuutit}min"
    return f"{minuutit}min"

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
            
        print(f"✅ TeräsBot käynnissä Railwayssa (15s sykli). Portti: {PORT}")

        app = web.Application()
        app.add_routes([web.get('/', self.api_status)])
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', PORT)
        await site.start()

    async def api_status(self, request): 
        return web.json_response({"status": "online"})

    async def close(self):
        if self.session: await self.session.close()
        if self.db_client: self.db_client.close()
        await super().close()

    async def hae_twitch_token(self):
        if self.twitch_token and time.time() < self.twitch_token_expires: return self.twitch_token
        url = "https://id.twitch.tv/oauth2/token"
        params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
        async with self.session.post(url, params=params) as resp:
            if resp.status == 200:
                data = await resp.json()
                self.twitch_token = data.get("access_token")
                self.twitch_token_expires = time.time() + data.get("expires_in", 3600) - 60
                return self.twitch_token
        return None

    @tasks.loop(seconds=15)
    async def main_loop(self):
        await asyncio.sleep(1) # Railway-varmistusviive
        
        t_token = await self.hae_twitch_token()
        kaikki_t_docs = await self.twitch_col.find({}).to_list(length=None)
        kaikki_k_docs = await self.kick_col.find({}).to_list(length=None)
        
        uniikit_t = list(set([d["nimi"] for d in kaikki_t_docs]))
        uniikit_k = list(set([d["nimi"] for d in kaikki_k_docs]))
        nyt_livessa = {}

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
                                "title": s['title'], "user": s['user_name'], "game": s['game_name'], 
                                "url": f"https://twitch.tv/{s['user_login']}", 
                                "img": s['thumbnail_url'].replace('{width}x{height}', '1280x720'), "color": 0x9146FF
                            }

        for knimi in uniikit_k:
            res = await tarkista_kick_api(knimi)
            if res.get("live"): nyt_livessa[f"kick-{knimi.lower()}"] = res

        self.viimeisin_live_status = nyt_livessa

        for guild in self.guilds:
            conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
            chan = guild.get_channel(conf.get("channel_id"))
            if not chan: continue

            palvelimen_seurattavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                    [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
            
            for key in palvelimen_seurattavat:
                stream_id = f"{guild.id}-{key}"
                live_rooli = guild.get_role(conf.get("live_role_id"))
                
                if key in nyt_livessa:
                    info = nyt_livessa[key]
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    
                    if not ilmoitettu:
                        await asyncio.sleep(0.5)
                        varmistus = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                        if varmistus: continue

                        aloitus = time.time()
                        emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                        emb.set_author(name=f"{info['user']} on nyt livenä!")
                        if info.get("game"): emb.add_field(name="Peli", value=info["game"], inline=True)
                        emb.add_field(name="Kesto", value="Juuri alkanut", inline=True)
                        emb.set_image(url=info["img"])
                        
                        ping_id = conf.get("ping_role_id")
                        content = f"<@&{ping_id}>" if ping_id else ""
                        
                        try:
                            msg = await chan.send(content=content, embed=emb)
                            await self.sent_alerts_col.update_one({"stream_key": stream_id}, 
                                {"$set": {"msg_id": msg.id, "aloitusaika": aloitus}}, upsert=True)
                            
                            t_nimi = key.split("-")[1]
                            m = discord.utils.get(guild.members, name=t_nimi)
                            if m and live_rooli: await m.add_roles(live_rooli)
                        except: pass
                    else:
                        # Päivitetään kesto viestiin striimin aikana
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        try:
                            msg = await chan.fetch_message(ilmoitettu["msg_id"])
                            e = msg.embeds[0]
                            e.set_field_at(1, name="Kesto", value=kesto, inline=True)
                            await msg.edit(content=f"🔴 **Livenä: {kesto}**", embed=e)
                        except: pass
                else:
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    if ilmoitettu:
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        try:
                            v = await chan.fetch_message(ilmoitettu["msg_id"])
                            e = v.embeds[0]
                            e.color = discord.Color.dark_grey()
                            e.set_author(name=f"{e.author.name.split(' on ')[0]} - Lähetys päättyi.")
                            if len(e.fields) > 1:
                                e.set_field_at(1, name="Kesto (Yhteensä)", value=kesto, inline=True)
                            e.set_image(url=None)
                            await v.edit(content=f"🏁 *Lähetys päättyi. Kesto: {kesto}*", embed=e)
                            
                            t_nimi = key.split("-")[1]
                            m = discord.utils.get(guild.members, name=t_nimi)
                            if m and live_rooli: await m.remove_roles(live_rooli)
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})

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

@bot.tree.command(name="twitch_lista", description="Näytä seurattavat ja live-tila")
async def twitch_lista(interaction: discord.Interaction):
    docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not docs: return await interaction.response.send_message("Tyhjä.")
    lista = []
    for d in docs:
        k = f"twitch-{d['nimi'].lower()}"
        s = " 🔴 **LIVE**" if k in bot.viimeisin_live_status else ""
        lista.append(f"• {d['nimi']}{s}")
    await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description="\n".join(lista), color=0x9146FF))

@bot.tree.command(name="kick_lista", description="Näytä seurattavat ja live-tila")
async def kick_lista(interaction: discord.Interaction):
    docs = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not docs: return await interaction.response.send_message("Tyhjä.")
    lista = []
    for d in docs:
        k = f"kick-{d['nimi'].lower()}"
        s = " 🔴 **LIVE**" if k in bot.viimeisin_live_status else ""
        lista.append(f"• {d['nimi']}{s}")
    await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-lista", description="\n".join(lista), color=0x53fc18))

@bot.tree.command(name="aseta_kanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Kanava: {kanava.mention}")

@bot.tree.command(name="twitch_lisaa")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Lisätty: {n}")

# --- TÄMÄ ON VIIMEINEN RIVI ---
bot.run(DISCORD_TOKEN)import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
from aiohttp import web
import time
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from curl_cffi.requests import AsyncSession
from dotenv import load_dotenv

load_dotenv()

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")
PORT = int(os.getenv("PORT", 8080))

MAX_CHANNELS = 75 

def laske_kesto(aloitusaika):
    if not aloitusaika: return ""
    kulunut = time.time() - aloitusaika
    tunnit = int(kulunut // 3600)
    minuutit = int((kulunut % 3600) // 60)
    if tunnit > 0:
        return f"{tunnit}h {minuutit}min"
    return f"{minuutit}min"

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
        if not self.main_loop.is_running(): self.main_loop.start()
        
        app = web.Application()
        app.add_routes([web.get('/', lambda r: web.json_response({"status": "ok"}))])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', PORT).start()

    async def hae_twitch_token(self):
        if self.twitch_token and time.time() < self.twitch_token_expires: return self.twitch_token
        url = "https://id.twitch.tv/oauth2/token"
        params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
        async with self.session.post(url, params=params) as resp:
            if resp.status == 200:
                data = await resp.json()
                self.twitch_token = data.get("access_token")
                self.twitch_token_expires = time.time() + data.get("expires_in", 3600) - 60
                return self.twitch_token
        return None

    @tasks.loop(seconds=15)
    async def main_loop(self):
        await asyncio.sleep(1)
        t_token = await self.hae_twitch_token()
        kaikki_t_docs = await self.twitch_col.find({}).to_list(length=None)
        kaikki_k_docs = await self.kick_col.find({}).to_list(length=None)
        
        uniikit_t = list(set([d["nimi"] for d in kaikki_t_docs]))
        uniikit_k = list(set([d["nimi"] for d in kaikki_k_docs]))
        nyt_livessa = {}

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
                                "title": s['title'], "user": s['user_name'], "game": s['game_name'], 
                                "url": f"https://twitch.tv/{s['user_login']}", 
                                "img": s['thumbnail_url'].replace('{width}x{height}', '1280x720'), "color": 0x9146FF
                            }

        for knimi in uniikit_k:
            res = await tarkista_kick_api(knimi)
            if res.get("live"): nyt_livessa[f"kick-{knimi.lower()}"] = res

        self.viimeisin_live_status = nyt_livessa

        for guild in self.guilds:
            conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
            chan = guild.get_channel(conf.get("channel_id"))
            if not chan: continue

            palvelimen_seurattavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                    [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
            
            for key in palvelimen_seurattavat:
                stream_id = f"{guild.id}-{key}"
                live_rooli = guild.get_role(conf.get("live_role_id"))
                
                if key in nyt_livessa:
                    info = nyt_livessa[key]
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    
                    if not ilmoitettu:
                        await asyncio.sleep(0.5)
                        varmistus = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                        if varmistus: continue

                        aloitus = time.time()
                        emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                        emb.set_author(name=f"{info['user']} on nyt livenä!")
                        if info.get("game"): emb.add_field(name="Peli", value=info["game"], inline=True)
                        emb.add_field(name="Kesto", value="Juuri alkanut", inline=True)
                        emb.set_image(url=info["img"])
                        
                        ping_id = conf.get("ping_role_id")
                        content = f"<@&{ping_id}>" if ping_id else ""
                        
                        try:
                            msg = await chan.send(content=content, embed=emb)
                            await self.sent_alerts_col.update_one({"stream_key": stream_id}, 
                                {"$set": {"msg_id": msg.id, "aloitusaika": aloitus}}, upsert=True)
                            
                            t_nimi = key.split("-")[1]
                            m = discord.utils.get(guild.members, name=t_nimi)
                            if m and live_rooli: await m.add_roles(live_rooli)
                        except: pass
                    else:
                        # PÄIVITYS: Päivitä kesto livenä olevaan viestiin
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        try:
                            msg = await chan.fetch_message(ilmoitettu["msg_id"])
                            emb = msg.embeds[0]
                            emb.set_field_at(1, name="Kesto", value=kesto, inline=True)
                            await msg.edit(content=f"🔴 **Livenä: {kesto}**", embed=emb)
                        except: pass
                else:
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    if ilmoitettu:
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        try:
                            v = await chan.fetch_message(ilmoitettu["msg_id"])
                            e = v.embeds[0]
                            e.color = discord.Color.dark_grey()
                            e.set_author(name=f"{e.author.name.split(' on ')[0]} - Lähetys päättyi.")
                            e.set_field_at(1, name="Kesto (Yhteensä)", value=kesto, inline=True)
                            e.set_image(url=None)
                            await v.edit(content=f"🏁 *Lähetys päättyi. Kesto: {kesto}*", embed=e)
                            
                            t_nimi = key.split("-")[1]
                            m = discord.utils.get(guild.members, name=t_nimi)
                            if m and live_rooli: await m.remove_roles(live_rooli)
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})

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
    docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not docs: return await interaction.response.send_message("Tyhjä.")
    lista = []
    for d in docs:
        key = f"twitch-{d['nimi'].lower()}"
        status = " 🔴 **LIVE**" if key in bot.viimeisin_live_status else ""
        lista.append(f"• {d['nimi']}{status}")
    await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description="\n".join(lista), color=0x9146FF))

@bot.tree.command(name="kick_lista")
async def kick_lista(interaction: discord.Interaction):
    docs = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not docs: return await interaction.response.send_message("Tyhjä.")
    lista = []
    for d in docs:
        key = f"kick-{d['nimi'].lower()}"
        status = " 🔴 **LIVE**" if key in bot.viimeisin_live_status else ""
        lista.append(f"• {d['nimi']}{status}")
    await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-lista", description="\n".join(lista), color=0x53fc18))

@bot.tree.command(name="twitch_lisaa")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Lisätty: {n}")

bot.run(DISCORD_TOKEN)import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
from aiohttp import web
import time
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from curl_cffi.requests import AsyncSession
from dotenv import load_dotenv

load_dotenv()

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")
PORT = int(os.getenv("PORT", 8080))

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
        self.viimeisin_live_status = {} # Reaaliaikainen tilatieto

    async def setup_hook(self):
        if self.session is None:
            self.session = aiohttp.ClientSession()
        
        if self.db_client is None:
            self.db_client = AsyncIOMotorClient(MONGO_URL)
        
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        await self.tree.sync()
        
        if not self.main_loop.is_running():
            self.main_loop.start()
            
        print(f"✅ TeräsBot käynnissä Railwayssa (15s sykli). Portti: {PORT}")

        app = web.Application()
        app.add_routes([web.get('/', self.api_status)])
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', PORT)
        await site.start()

    async def api_status(self, request): 
        return web.json_response({"status": "online"})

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
                self.twitch_token_expires = time.time() + data.get("expires_in", 3600) - 60
                return self.twitch_token
        return None

    @tasks.loop(seconds=15)
    async def main_loop(self):
        await asyncio.sleep(1) # Railway-varmistusviive
        
        t_token = await self.hae_twitch_token()
        kaikki_t_docs = await self.twitch_col.find({}).to_list(length=None)
        kaikki_k_docs = await self.kick_col.find({}).to_list(length=None)
        
        uniikit_t = list(set([d["nimi"] for d in kaikki_t_docs]))
        uniikit_k = list(set([d["nimi"] for d in kaikki_k_docs]))
        nyt_livessa = {}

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
                                "title": s['title'], "user": s['user_name'], "game": s['game_name'], 
                                "url": f"https://twitch.tv/{s['user_login']}", 
                                "img": s['thumbnail_url'].replace('{width}x{height}', '1280x720'), "color": 0x9146FF
                            }

        for knimi in uniikit_k:
            res = await tarkista_kick_api(knimi)
            if res.get("live"): nyt_livessa[f"kick-{knimi.lower()}"] = res

        self.viimeisin_live_status = nyt_livessa # Päivitetään globaali tilatieto

        for guild in self.guilds:
            conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
            chan = guild.get_channel(conf.get("channel_id"))
            if not chan: continue

            palvelimen_seurattavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                    [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
            
            for key in palvelimen_seurattavat:
                stream_id = f"{guild.id}-{key}"
                live_rooli = guild.get_role(conf.get("live_role_id"))
                
                if key in nyt_livessa:
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    if not ilmoitettu:
                        await asyncio.sleep(0.5) # Double-lock viive
                        varmistus = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                        if varmistus: continue

                        info = nyt_livessa[key]
                        emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                        emb.set_author(name=f"{info['user']} on nyt livenä!")
                        if info.get("game"): emb.add_field(name="Peli", value=info["game"], inline=True)
                        emb.set_image(url=info["img"])
                        
                        ping_id = conf.get("ping_role_id")
                        content = f"<@&{ping_id}>" if ping_id else ""
                        
                        try:
                            msg = await chan.send(content=content, embed=emb)
                            await self.sent_alerts_col.update_one({"stream_key": stream_id}, {"$set": {"msg_id": msg.id}}, upsert=True)
                            
                            t_nimi = key.split("-")[1]
                            m = discord.utils.get(guild.members, name=t_nimi)
                            if m and live_rooli: await m.add_roles(live_rooli)
                        except: pass
                else:
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    if ilmoitettu:
                        try:
                            v = await chan.fetch_message(ilmoitettu["msg_id"])
                            e = v.embeds[0]
                            e.color = discord.Color.dark_grey()
                            e.set_author(name=f"{e.author.name.split(' on ')[0]} - Lähetys päättyi.")
                            e.set_image(url=None)
                            await v.edit(content="🔴 *Lähetys päättyi.*", embed=e)
                            
                            t_nimi = key.split("-")[1]
                            m = discord.utils.get(guild.members, name=t_nimi)
                            if m and live_rooli: await m.remove_roles(live_rooli)
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})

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

# --- KOMENNOT ---

@bot.tree.command(name="ohje", description="Näytä botin käyttöohjeet")
async def ohje(interaction: discord.Interaction):
    emb = discord.Embed(title="🤖 Teräsbot - Käyttöohjeet", color=0x3498db)
    emb.description = f"Tässä on komennot botin käyttöön. Raja: **75 kanavaa** per palvelin."
    emb.add_field(name="⚙️ Asetukset (Admin)", value=(
        "`/aseta_kanava #kanava` - Ilmoituskanava.\n"
        "`/aseta_rooli @rooli` - Ping-rooli.\n"
        "`/aseta_live_rooli @rooli` - Automaattinen live-rooli.\n"
        "`/aseta_tervetuloa #kanava` - Tervetulokanava."
    ), inline=False)
    emb.add_field(name="➕ Seurannan lisääminen", value=(
        "`/twitch_lisaa [nimi]` - Yksi Twitch-kanava.\n"
        "`/twitch_massalisaa [nimet]` - Useita nimiä (erota välilyönnillä).\n"
        "`/kick_lisaa [nimi]` - Kick-kanava."
    ), inline=False)
    emb.add_field(name="📋 Hallinta", value=(
        "`/twitch_lista | /kick_lista` - Näytä seuratut.\n"
        "`/poista [nimi]` - Lopeta seuranta.\n"
        "`/nollaa` - Tyhjennä kaikki asetukset."
    ), inline=False)
    await interaction.response.send_message(embed=emb)

@bot.tree.command(name="aseta_kanava", description="Aseta ilmoituskanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Ilmoituskanava: {kanava.mention}")

@bot.tree.command(name="aseta_rooli", description="Aseta pingattava rooli")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"ping_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Ping-rooli: {rooli.name}")

@bot.tree.command(name="aseta_live_rooli", description="Aseta automaattinen live-rooli")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_live_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"live_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Live-rooli: {rooli.name}")

@bot.tree.command(name="aseta_tervetuloa", description="Aseta tervetulokanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_tervetuloa(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Tervetulokanava: {kanava.mention}")

@bot.tree.command(name="twitch_lisaa", description="Lisää yksi Twitch-kanava")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Seurataan Twitchissä: {n}")

@bot.tree.command(name="twitch_massalisaa", description="Lisää useita Twitch-kanavia (erota välilyönnillä)")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_massalisaa(interaction: discord.Interaction, nimet: str):
    await interaction.response.defer()
    for n in nimet.lower().split():
        await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.followup.send("✅ Kanavat lisätty.")

@bot.tree.command(name="kick_lisaa", description="Lisää Kick-kanava")
@app_commands.checks.has_permissions(administrator=True)
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.kick_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Seurataan Kickissä: {n}")

@bot.tree.command(name="twitch_lista", description="Näytä seurattavat Twitch-kanavat")
async def twitch_lista(interaction: discord.Interaction):
    docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not docs:
        return await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description="Tyhjä.", color=0x9146FF))
    
    lista_str = ""
    for d in docs:
        key = f"twitch-{d['nimi'].lower()}"
        status = " 🔴 **LIVE**" if key in bot.viimeisin_live_status else ""
        lista_str += f"• {d['nimi']}{status}\n"
        
    await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description=lista_str, color=0x9146FF))

@bot.tree.command(name="kick_lista", description="Näytä seurattavat Kick-kanavat")
async def kick_lista(interaction: discord.Interaction):
    docs = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not docs:
        return await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-lista", description="Tyhjä.", color=0x53fc18))
        
    lista_str = ""
    for d in docs:
        key = f"kick-{d['nimi'].lower()}"
        status = " 🔴 **LIVE**" if key in bot.viimeisin_live_status else ""
        lista_str += f"• {d['nimi']}{status}\n"
        
    await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-lista", description=lista_str, color=0x53fc18))

@bot.tree.command(name="poista", description="Lopeta kanavan seuranta")
@app_commands.checks.has_permissions(administrator=True)
async def poista(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
    await bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
    await interaction.response.send_message(f"🗑️ Poistettu: {n}")

@bot.tree.command(name="nollaa", description="Tyhjennä kaikki asetukset ja listat")
@app_commands.checks.has_permissions(administrator=True)
async def nollaa(interaction: discord.Interaction):
    await bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
    await bot.kick_col.delete_many({"guild_id": interaction.guild.id})
    await bot.config_col.delete_one({"guild_id": interaction.guild.id})
    await interaction.response.send_message("⚠️ Kaikki asetukset nollattu.")

bot.run(DISCORD_TOKEN)


