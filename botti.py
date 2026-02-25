import os
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
from aiohttp import web
import time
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

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        self.db_client = AsyncIOMotorClient(MONGO_URL)
        db = self.db_client["terasbot_db"]
        
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        await self.tree.sync()
        if not self.main_loop.is_running():
            self.main_loop.start()
        print(f"✅ TeräsBot valmis. Kaikki kuvan toiminnot ladattu.")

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

    # --- TERVETULOTOIMINTO ---
    async def on_member_join(self, member):
        conf = await self.config_col.find_one({"guild_id": member.guild.id})
        if conf and conf.get("welcome_channel_id"):
            chan = member.guild.get_channel(conf["welcome_channel_id"])
            if chan:
                emb = discord.Embed(description=f"Tervetuloa palvelimelle {member.mention}!", color=0x3498db)
                try: await chan.send(embed=emb)
                except: pass

    # --- PÄÄSILMUKKA (STRIMIT) ---
    @tasks.loop(seconds=60)
    async def main_loop(self):
        t_token = await self.hae_twitch_token()
        kaikki_t_docs = await self.twitch_col.find({}).to_list(length=None)
        kaikki_k_docs = await self.kick_col.find({}).to_list(length=None)
        
        uniikit_t_nimet = list(set([d["nimi"] for d in kaikki_t_docs]))
        uniikit_k_nimet = list(set([d["nimi"] for d in kaikki_k_docs]))
        globaalisti_livessa = {}

        if t_token and uniikit_t_nimet:
            for i in range(0, len(uniikit_t_nimet), 100):
                chunk = uniikit_t_nimet[i:i+100]
                url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in chunk])
                headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
                async with self.session.get(url, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for s in data.get("data", []):
                            img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
                            globaalisti_livessa[f"twitch-{s['user_login'].lower()}"] = {
                                "title": s['title'], "user": s['user_name'], "game": s['game_name'], 
                                "url": f"https://twitch.tv/{s['user_login']}", "img": img, "color": 0x9146FF
                            }

        for knimi in uniikit_k_nimet:
            res = await tarkista_kick_api(knimi)
            if res.get("live"): globaalisti_livessa[f"kick-{knimi.lower()}"] = res

        for guild in self.guilds:
            conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
            chan = guild.get_channel(conf.get("channel_id"))
            if not chan: continue

            palvelimen_kanavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
            
            for key in palvelimen_kanavat:
                stream_id = f"{guild.id}-{key}"
                live_rooli = guild.get_role(conf.get("live_role_id"))
                
                if key in globaalisti_livessa:
                    info = globaalisti_livessa[key]
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    
                    if not ilmoitettu:
                        emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                        emb.set_author(name=f"{info['user']} on nyt livenä!")
                        if info.get("game"): emb.add_field(name="Peli", value=info["game"], inline=True)
                        if info.get("img"): emb.set_image(url=info["img"])
                        
                        ping_id = conf.get("ping_role_id")
                        content = f"<@&{ping_id}>" if ping_id else ""
                        
                        try:
                            msg = await chan.send(content=content, embed=emb)
                            await self.sent_alerts_col.update_one({"stream_key": stream_id}, {"$set": {"msg_id": msg.id, "channel_id": chan.id}}, upsert=True)
                            
                            t_nimi = key.split("-")[1]
                            m = discord.utils.get(guild.members, name=t_nimi)
                            if m and live_rooli: await m.add_roles(live_rooli)
                        except: pass
                else:
                    # Offline - Muokkaus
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

# --- KUVAN MUKAISET KOMENNOT ---

@bot.tree.command(name="ohje", description="Näytä botin käyttöohjeet")
async def ohje(interaction: discord.Interaction):
    emb = discord.Embed(title="🤖 Teräsbot - Käyttöohjeet", color=0x3498db)
    emb.description = f"Tässä on komennot botin käyttöön. Raja: **{MAX_CHANNELS} kanavaa**."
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

@bot.tree.command(name="twitch_lisaa", description="Lisää Twitch-kanava")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Twitch seurataan: {n}")

@bot.tree.command(name="twitch_massalisaa", description="Lisää monta kanavaa")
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
    await interaction.response.send_message(f"✅ Kick seurataan: {n}")

@bot.tree.command(name="twitch_lista", description="Näytä Twitch-lista")
async def twitch_lista(interaction: discord.Interaction):
    docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    lista = "\n".join([f"• {d['nimi']}" for d in docs]) if docs else "Tyhjä."
    await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description=lista, color=0x9146FF))

@bot.tree.command(name="kick_lista", description="Näytä Kick-lista")
async def kick_lista(interaction: discord.Interaction):
    docs = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    lista = "\n".join([f"• {d['nimi']}" for d in docs]) if docs else "Tyhjä."
    await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-lista", description=lista, color=0x53fc18))

@bot.tree.command(name="poista", description="Lopeta seuranta")
@app_commands.checks.has_permissions(administrator=True)
async def poista(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
    await bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
    await interaction.response.send_message(f"🗑️ Poistettu: {n}")

@bot.tree.command(name="nollaa", description="Nollaa kaikki")
@app_commands.checks.has_permissions(administrator=True)
async def nollaa(interaction: discord.Interaction):
    await bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
    await bot.kick_col.delete_many({"guild_id": interaction.guild.id})
    await bot.config_col.delete_one({"guild_id": interaction.guild.id})
    await interaction.response.send_message("⚠️ Kaikki asetukset nollattu.")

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

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        self.db_client = AsyncIOMotorClient(MONGO_URL)
        db = self.db_client["terasbot_db"]
        
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        await self.tree.sync()
        if not self.main_loop.is_running():
            self.main_loop.start()
        print(f"✅ TeräsBot on valmis ja kaikki toiminnot aktivoitu.")

        # Health Check API
        app = web.Application()
        app.add_routes([web.get('/', self.api_status)])
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', PORT)
        await site.start()

    async def api_status(self, request): 
        return web.json_response({"status": "online"})

    async def close(self):
        """Sulkee istunnot siististi botin sammuessa."""
        if self.session:
            await self.session.close()
        if self.db_client:
            self.db_client.close()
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

    # --- TERVETULOTOIMINTO ---
    async def on_member_join(self, member):
        conf = await self.config_col.find_one({"guild_id": member.guild.id})
        if not conf or not conf.get("welcome_channel_id"): return
        
        chan = member.guild.get_channel(conf["welcome_channel_id"])
        if chan:
            emb = discord.Embed(
                title=f"Tervetuloa!", 
                description=f"Moi {member.mention}! Tervetuloa palvelimelle **{member.guild.name}**.", 
                color=0x2ecc71
            )
            emb.set_thumbnail(url=member.display_avatar.url)
            try: await chan.send(embed=emb)
            except: pass

    # --- PÄÄSILMUKKA ---
    @tasks.loop(seconds=60)
    async def main_loop(self):
        t_token = await self.hae_twitch_token()
        kaikki_t_docs = await self.twitch_col.find({}).to_list(length=None)
        kaikki_k_docs = await self.kick_col.find({}).to_list(length=None)
        
        uniikit_t_nimet = list(set([d["nimi"] for d in kaikki_t_docs]))
        uniikit_k_nimet = list(set([d["nimi"] for d in kaikki_k_docs]))
        globaalisti_livessa = {}

        # Twitch haku paloissa (Chunking 100 kpl)
        if t_token and uniikit_t_nimet:
            for i in range(0, len(uniikit_t_nimet), 100):
                chunk = uniikit_t_nimet[i:i+100]
                url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in chunk])
                headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
                try:
                    async with self.session.get(url, headers=headers) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            for s in data.get("data", []):
                                img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
                                globaalisti_livessa[f"twitch-{s['user_login'].lower()}"] = {
                                    "title": s['title'], "user": s['user_name'], "game": s['game_name'], 
                                    "url": f"https://twitch.tv/{s['user_login']}", "img": img, "color": 0x9146FF
                                }
                except: pass

        # Kick haku
        for knimi in uniikit_k_nimet:
            res = await tarkista_kick_api(knimi)
            if res.get("live"): globaalisti_livessa[f"kick-{knimi.lower()}"] = res

        # Päivitykset palvelimittain
        for guild in self.guilds:
            conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
            chan_id = conf.get("channel_id")
            if not chan_id: continue
            
            chan = guild.get_channel(chan_id)
            if not chan: continue

            palvelimen_kanavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
            
            for key in palvelimen_kanavat:
                stream_id = f"{guild.id}-{key}"
                live_rooli = guild.get_role(conf.get("live_role_id"))
                
                if key in globaalisti_livessa:
                    info = globaalisti_livessa[key]
                    
                    # Live-roolin hallinta
                    t_nimi = key.split("-")[1]
                    member = discord.utils.get(guild.members, name=t_nimi)
                    if member and live_rooli and live_rooli not in member.roles:
                        try: await member.add_roles(live_rooli)
                        except: pass

                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    if not ilmoitettu:
                        emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                        emb.set_author(name=f"{info['user']} on nyt livenä!")
                        if info.get("game"): emb.add_field(name="Peli", value=info["game"], inline=True)
                        if info.get("img"): emb.set_image(url=info["img"])
                        
                        ping_id = conf.get("ping_role_id")
                        content = f"<@&{ping_id}>" if ping_id else ""
                        
                        try:
                            msg = await chan.send(content=content, embed=emb)
                            await self.sent_alerts_col.update_one(
                                {"stream_key": stream_id},
                                {"$set": {"msg_id": msg.id, "guild_id": guild.id, "channel_id": chan.id}},
                                upsert=True
                            )
                        except: pass
                else:
                    # Offline - Viestin muokkaus (Edit)
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    if ilmoitettu:
                        t_nimi = key.split("-")[1]
                        member = discord.utils.get(guild.members, name=t_nimi)
                        if member and live_rooli and live_rooli in member.roles:
                            try: await member.remove_roles(live_rooli)
                            except: pass

                        try:
                            msg_chan = self.get_channel(ilmoitettu["channel_id"])
                            if msg_chan:
                                v = await msg_chan.fetch_message(ilmoitettu["msg_id"])
                                if v.embeds:
                                    old_emb = v.embeds[0]
                                    old_emb.color = discord.Color.dark_grey()
                                    old_emb.set_author(name=f"{old_emb.author.name.split(' on ')[0]} - Lähetys päättyi.")
                                    old_emb.set_image(url=None)
                                    await v.edit(content="🔴 *Lähetys päättyi.*", embed=old_emb)
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})

bot = TerasBot()

# --- APUFUNKTIOT ---
async def tarkista_kick_api(nimi):
    url = f"https://kick.com/api/v1/channels/{nimi}"
    async with AsyncSession(impersonate="chrome110") as session:
        try:
            resp = await session.get(url, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("livestream"):
                    ls = data["livestream"]
                    return {"live": True, "user": data["user"]["username"], "title": ls["session_title"], 
                            "url": f"https://kick.com/{nimi}", "game": ls["categories"][0]["name"] if ls["categories"] else "Kick", 
                            "img": data["user"]["profile_pic"], "color": 0x53fc18}
        except: pass
    return {"live": False}

# --- KOMENNOT ---

@bot.tree.command(name="ohje", description="Näytä botin käyttöohjeet")
async def ohje(interaction: discord.Interaction):
    embed = discord.Embed(title="🤖 Teräsbot - Käyttöohjeet", color=0x3498db)
    embed.add_field(name="⚙️ Asetukset", value="`/aseta_kanava`, `/aseta_rooli`, `/aseta_live_rooli`, `/aseta_tervetuloa`", inline=False)
    embed.add_field(name="➕ Seuranta", value="`/twitch_lisaa`, `/twitch_massalisaa`, `/kick_lisaa`", inline=False)
    embed.add_field(name="📋 Hallinta", value="`/twitch_lista`, `/kick_lista`, `/poista`, `/nollaa`", inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="twitch_massalisaa", description="Lisää useita Twitch-kanavia (erota välilyönnillä)")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_massalisaa(interaction: discord.Interaction, nimet: str):
    await interaction.response.defer()
    lisatty = 0
    for n in nimet.lower().split():
        count = await bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
        if count < MAX_CHANNELS:
            await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
            lisatty += 1
    await interaction.followup.send(f"✅ Lisätty {lisatty} Twitch-kanavaa.")

@bot.tree.command(name="poista", description="Poista kanava seurannasta (Twitch/Kick)")
@app_commands.checks.has_permissions(administrator=True)
async def poista(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    r1 = await bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
    r2 = await bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
    await interaction.response.send_message(f"🗑️ Poistettu: **{n}**" if (r1.deleted_count or r2.deleted_count) else "❓ Kanavaa ei löytynyt.")

@bot.tree.command(name="nollaa", description="Tyhjennä kaikki asetukset ja listat")
@app_commands.checks.has_permissions(administrator=True)
async def nollaa(interaction: discord.Interaction):
    gid = interaction.guild.id
    await bot.twitch_col.delete_many({"guild_id": gid})
    await bot.kick_col.delete_many({"guild_id": gid})
    await bot.config_col.delete_one({"guild_id": gid})
    await interaction.response.send_message("⚠️ Kaikki tiedot nollattu tältä palvelimelta.")

@bot.tree.command(name="aseta_kanava", description="Valitse ilmoituskanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Ilmoituskanava: {kanava.mention}")

@bot.tree.command(name="aseta_tervetuloa", description="Valitse tervetulokanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_tervetuloa(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"👋 Tervetulokanava: {kanava.mention}")

@bot.tree.command(name="aseta_live_rooli", description="Rooli joka annetaan livenä oleville")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_live_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"live_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Live-rooli: **{rooli.name}**")

@bot.tree.command(name="aseta_rooli", description="Rooli jota pingataan striimin alkaessa")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"ping_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"🔔 Ping-rooli: **{rooli.name}**")

@bot.tree.command(name="twitch_lisaa", description="Lisää yksi Twitch-kanava")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Seurataan nyt: **{n}** (Twitch)")

@bot.tree.command(name="kick_lisaa", description="Lisää yksi Kick-kanava")
@app_commands.checks.has_permissions(administrator=True)
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.kick_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Seurataan nyt: **{n}** (Kick)")

@bot.tree.command(name="twitch_lista", description="Näytä seurattavat Twitch-kanavat")
async def twitch_lista(interaction: discord.Interaction):
    kanavat = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    lista = "\n".join([f"• {k['nimi']}" for k in kanavat]) if kanavat else "Ei kanavia."
    await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-seuranta", description=lista, color=0x9146FF))

@bot.tree.command(name="kick_lista", description="Näytä seurattavat Kick-kanavat")
async def kick_lista(interaction: discord.Interaction):
    kanavat = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    lista = "\n".join([f"• {k['nimi']}" for k in kanavat]) if kanavat else "Ei kanavia."
    await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-seuranta", description=lista, color=0x53fc18))

bot.run(DISCORD_TOKEN)

