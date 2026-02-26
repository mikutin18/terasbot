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

# --- LOKITUS ---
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
    return (str(t) + "h " + str(m) + "min") if t > 0 else (str(m) + "min")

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
        app.add_routes([web.get('/', lambda r: web.json_response({"status": "online"}))])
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
                    self.twitch_token = d["access_token"]
                    self.twitch_token_expires = time.time() + d["expires_in"] - 60
                    return self.twitch_token
        except: return None

    async def on_member_join(self, member):
        conf = await self.config_col.find_one({"guild_id": member.guild.id})
        if conf and conf.get("welcome_channel_id"):
            chan = member.guild.get_channel(conf["welcome_channel_id"])
            if chan:
                embed = discord.Embed(
                    description=f"Tervetuloa palvelimelle {member.mention}!", 
                    color=0x3498db
                )
                try: await chan.send(embed=embed)
                except: pass

    @tasks.loop(seconds=30)
    async def main_loop(self):
        try:
            t_token = await self.hae_twitch_token()
            t_docs = await self.twitch_col.find({}).to_list(None)
            k_docs = await self.kick_col.find({}).to_list(None)
            
            nyt_livessa = {}
            u_t = list(set([d["nimi"] for d in t_docs]))
            if t_token and u_t:
                for i in range(0, len(u_t), 100):
                    url = "https://api.twitch.tv/helix/streams?" + "&".join(["user_login=" + n for n in u_t[i:i+100]])
                    headers = {"Client-ID": TWITCH_ID, "Authorization": "Bearer " + t_token}
                    async with self.session.get(url, headers=headers) as r:
                        if r.status == 200:
                            for s in (await r.json()).get("data", []):
                                nyt_livessa["twitch-" + s['user_login'].lower()] = {
                                    "title": s['title'], "user": s['user_name'], "login": s['user_login'],
                                    "game": s['game_name'], "url": "https://twitch.tv/" + s['user_login'],
                                    "img": s['thumbnail_url'].replace('{width}x{height}', '1280x720'), "color": 0x9146FF
                                }

            for knimi in list(set([d["nimi"] for d in k_docs])):
                res = await tarkista_kick_api(knimi)
                if res.get("live"): nyt_livessa["kick-" + knimi.lower()] = res
                await asyncio.sleep(0.5)

            self.viimeisin_live_status = nyt_livessa

            for guild in self.guilds:
                conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
                chan = guild.get_channel(conf.get("channel_id"))
                if not chan: continue

                seurattavat = [f"twitch-{d['nimi']}" for d in t_docs if d["guild_id"] == guild.id] + \
                              [f"kick-{d['nimi']}" for d in k_docs if d["guild_id"] == guild.id]

                for key in seurattavat:
                    stream_id = str(guild.id) + "-" + key
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})

                    if key in nyt_livessa:
                        info = nyt_livessa[key]
                        if not ilmoitettu:
                            emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                            emb.set_author(name=info["user"] + " on livenä!")
                            emb.add_field(name="Peli", value=info["game"], inline=True)
                            emb.add_field(name="Kesto", value="Juuri alkanut", inline=True)
                            emb.set_image(url=info["img"])
                            p_id = conf.get('ping_role_id')
                            msg = await chan.send(content=("<@&" + str(p_id) + ">" if p_id else ""), embed=emb)
                            await self.sent_alerts_col.update_one({"stream_key": stream_id}, {"$set": {"msg_id": msg.id, "aloitusaika": time.time()}}, upsert=True)
                            
                            # Automaattinen live-rooli
                            live_rooli_id = conf.get("live_role_id")
                            if live_rooli_id:
                                member = guild.get_member_named(info["user"])
                                if member:
                                    role = guild.get_role(live_rooli_id)
                                    if role: await member.add_roles(role)
                        else:
                            kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                            try:
                                msg = await chan.fetch_message(ilmoitettu["msg_id"])
                                e = msg.embeds[0]
                                e.set_field_at(1, name="Kesto", value=kesto)
                                await msg.edit(content="🔴 **Livenä: " + kesto + "**", embed=e)
                            except: pass
                    elif ilmoitettu:
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        try:
                            v = await chan.fetch_message(ilmoitettu["msg_id"])
                            e = v.embeds[0]
                            e.color = discord.Color.dark_grey()
                            e.set_image(url=None)
                            e.set_author(name=e.author.name.split(" on ")[0] + " - Lähetys päättyi.")
                            await v.edit(content="🏁 *Striimi päättyi. Kesto: " + kesto + "*", embed=e)
                            
                            # Poista live-rooli
                            live_rooli_id = conf.get("live_role_id")
                            if live_rooli_id:
                                member = guild.get_member_named(e.author.name.split(" on ")[0])
                                if member:
                                    role = guild.get_role(live_rooli_id)
                                    if role: await member.remove_roles(role)
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})
        except Exception as e: logger.error(f"Virhe: {e}")

bot = TerasBot()

async def tarkista_kick_api(nimi):
    async with AsyncSession(impersonate="chrome110") as s:
        try:
            r = await s.get("https://kick.com/api/v1/channels/" + nimi)
            if r.status_code == 200:
                d = r.json()
                if d.get("livestream"):
                    ls = d["livestream"]
                    return {"live": True, "user": d["user"]["username"], "title": ls["session_title"], 
                            "url": "https://kick.com/" + nimi, "game": ls["categories"][0]["name"] if ls["categories"] else "Kick", 
                            "img": d["user"]["profile_pic"], "color": 0x53fc18}
        except: pass
    return {"live": False}

# --- KOMENNOT (OHJEKUVAN MUKAISESTI) ---

@bot.tree.command(name="ohje", description="Näytä botin käyttöohjeet")
async def ohje(interaction: discord.Interaction):
    emb = discord.Embed(title="🤖 Teräsbot - Käyttöohjeet", color=0x3498db)
    emb.description = "Tässä on komennot botin käyttöön. Raja: **75 kanavaa**."
    
    emb.add_field(name="⚙️ Asetukset (Admin)", value=(
        "`/aseta_kanava #kanava` - Ilmoituskanava\n"
        "`/aseta_rooli @rooli` - Ping-rooli\n"
        "`/aseta_live_rooli @rooli` - Automaattinen live-rooli\n"
        "`/aseta_tervetuloa #kanava` - Tervetulokanava"
    ), inline=False)
    
    emb.add_field(name="➕ Seurannan lisääminen", value=(
        "`/twitch_lisaa [nimi]` - Yksi Twitch-kanava\n"
        "`/twitch_massalisaa [nimet]` - Useita nimiä (erota välilyönnillä)\n"
        "`/kick_lisaa [nimi]` - Kick-kanava"
    ), inline=False)
    
    emb.add_field(name="📋 Hallinta", value=(
        "`/twitch_lista` | `/kick_lista` - Näytä seuratut\n"
        "`/poista [nimi]` - Lopeta seuranta\n"
        "`/nollaa` - Tyhjennä kaikki asetukset"
    ), inline=False)
    
    await interaction.response.send_message(embed=emb)

# ASETUKSET
@bot.tree.command(name="aseta_kanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Ilmoituskanava: {kanava.mention}")

@bot.tree.command(name="aseta_rooli")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"ping_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Ping-rooli: {rooli.name}")

@bot.tree.command(name="aseta_live_rooli")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_live_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"live_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Automaattinen live-rooli: {rooli.name}")

@bot.tree.command(name="aseta_tervetuloa")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_tervetuloa(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Tervetulokanava: {kanava.mention}")

# SEURANTA
@bot.tree.command(name="twitch_lisaa")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Seurataan Twitchissä: {nimi}")

@bot.tree.command(name="twitch_massalisaa")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_massalisaa(interaction: discord.Interaction, nimet: str):
    lista = nimet.lower().split()
    for n in lista:
        await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Lisätty {len(lista)} kanavaa seurantaan.")

@bot.tree.command(name="kick_lisaa")
@app_commands.checks.has_permissions(administrator=True)
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    await bot.kick_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Seurataan Kickissä: {nimi}")

# HALLINTA
@bot.tree.command(name="twitch_lista")
async def twitch_lista(interaction: discord.Interaction):
    docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(None)
    txt = "\n".join(["• " + d["nimi"] + (" 🔴" if ("twitch-"+d["nimi"].lower()) in bot.viimeisin_live_status else "") for d in docs])
    await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-seuranta", description=txt if txt else "Ei seurattavia.", color=0x9146FF))

@bot.tree.command(name="kick_lista")
async def kick_lista(interaction: discord.Interaction):
    docs = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(None)
    txt = "\n".join(["• " + d["nimi"] + (" 🔴" if ("kick-"+d["nimi"].lower()) in bot.viimeisin_live_status else "") for d in docs])
    await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-seuranta", description=txt if txt else "Ei seurattavia.", color=0x53fc18))

@bot.tree.command(name="poista")
@app_commands.checks.has_permissions(administrator=True)
async def poista(interaction: discord.Interaction, nimi: str):
    n = nimi.lower().strip()
    await bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
    await bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": n})
    await interaction.response.send_message(f"🗑️ Poistettu: {n}")

@bot.tree.command(name="nollaa")
@app_commands.checks.has_permissions(administrator=True)
async def nollaa(interaction: discord.Interaction):
    await bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
    await bot.kick_col.delete_many({"guild_id": interaction.guild.id})
    await bot.config_col.delete_one({"guild_id": interaction.guild.id})
    await interaction.response.send_message("⚠️ Kaikki asetukset ja kanavat nollattu palvelimelta.")

# KÄYNNISTYS
if not DISCORD_TOKEN:
    logger.error("❌ DISCORD_TOKEN puuttuu!")
else:
    try:
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        logger.error(f"❌ Virhe käynnistyksessä: {e}")
