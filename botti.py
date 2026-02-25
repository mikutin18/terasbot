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
        print(f"✅ TeräsBot on valmis ja slash-komennot synkronoitu.")

        app = web.Application()
        app.add_routes([web.get('/', self.api_status)])
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', PORT)
        await site.start()

    async def api_status(self, request): 
        return web.json_response({"status": "online"})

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

    @tasks.loop(seconds=60)
    async def main_loop(self):
        t_token = await self.hae_twitch_token()
        kaikki_t_docs = await self.twitch_col.find({}).to_list(length=None)
        kaikki_k_docs = await self.kick_col.find({}).to_list(length=None)
        
        uniikit_t_nimet = list(set([d["nimi"] for d in kaikki_t_docs]))
        uniikit_k_nimet = list(set([d["nimi"] for d in kaikki_k_docs]))
        globaalisti_livessa = {}

        if t_token and uniikit_t_nimet:
            # Twitch API rajoittaa noutoa, tehdään osissa jos nimiä on paljon
            url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in uniikit_t_nimet[:100]])
            headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
            async with self.session.get(url, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for s in data.get("data", []):
                        img = s['thumbnail_url'].replace('{width}x{height}', '1280x720')
                        globaalisti_livessa[f"twitch-{s['user_login'].lower()}"] = {
                            "title": s['title'], "user": s['user_name'], "game": s['game_name'], 
                            "url": f"https://twitch.tv/{s['user_login']}", "img": img, "color": 0x9146FF,
                            "user_login": s['user_login'].lower()
                        }

        for knimi in uniikit_k_nimet:
            res = await tarkista_kick_api(knimi)
            if res["live"]: globaalisti_livessa[f"kick-{knimi.lower()}"] = res

        for guild in self.guilds:
            conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
            chan_id = conf.get("channel_id")
            if not chan_id: continue
            
            chan = guild.get_channel(chan_id)
            live_rooli = guild.get_role(conf.get("live_role_id"))
            
            if not chan: continue

            palvelimen_kanavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
            
            for key in palvelimen_kanavat:
                stream_id = f"{guild.id}-{key}"
                
                if key in globaalisti_livessa:
                    info = globaalisti_livessa[key]
                    
                    if live_rooli:
                        t_nimi = key.split("-")[1]
                        member = discord.utils.get(guild.members, name=t_nimi)
                        if member and live_rooli not in member.roles:
                            try: await member.add_roles(live_rooli)
                            except: pass

                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    if not ilmoitettu:
                        emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                        emb.set_author(name=f"{info['user']} on nyt livenä!")
                        if info.get("game"): emb.add_field(name="Peli", value=info["game"], inline=True)
                        emb.set_footer(text=f"TeräsBot | Raja: {MAX_CHANNELS} kanavaa")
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
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    if ilmoitettu:
                        if live_rooli:
                            t_nimi = key.split("-")[1]
                            member = discord.utils.get(guild.members, name=t_nimi)
                            if member and live_rooli in member.roles:
                                try: await member.remove_roles(live_rooli)
                                except: pass

                        try:
                            msg_chan = self.get_channel(ilmoitettu["channel_id"])
                            if msg_chan:
                                vanha_viesti = await msg_chan.fetch_message(ilmoitettu["msg_id"])
                                await vanha_viesti.delete()
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})

bot = TerasBot()

# --- APUFUNKTIOT ---

async def tarkista_kick_api(nimi):
    url = f"https://kick.com/api/v1/channels/{nimi}"
    async with AsyncSession(impersonate="chrome110") as session:
        try:
            resp = await session.get(url)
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
    try: await interaction.response.defer()
    except: return
    
    embed = discord.Embed(title="🤖 Teräsbot - Käyttöohjeet", color=0x3498db)
    embed.description = f"Tässä on komennot botin käyttöön. Raja: **{MAX_CHANNELS} kanavaa**."
    embed.add_field(name="⚙️ Asetukset (Admin)", value=(
        "`/aseta_kanava #kanava` - Ilmoituskanava.\n"
        "`/aseta_rooli @rooli` - Ping-rooli.\n"
        "`/aseta_live_rooli @rooli` - Automaattinen live-rooli."
    ), inline=False)
    embed.add_field(name="💜 Twitch", value=(
        "`/twitch_lisaa [nimi]` - Lisää kanava.\n"
        "`/twitch_lista` - Näytä seurattavat.\n"
        "`/twitch_poista [nimi]` - Poista kanava.\n"
        "`/twitch_tyhjenna` - Tyhjennä koko lista."
    ), inline=True)
    embed.add_field(name="💚 Kick", value=(
        "`/kick_lisaa [nimi]` - Lisää kanava.\n"
        "`/kick_lista` - Näytä seurattavat.\n"
        "`/kick_poista [nimi]` - Poista kanava.\n"
        "`/kick_tyhjenna` - Tyhjennä koko lista."
    ), inline=True)
    await interaction.followup.send(embed=embed)

# --- TWITCH KOMENNOT ---

@bot.tree.command(name="twitch_lisaa", description="Lisää Twitch-kanava seurantaan")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    if not interaction.guild: return
    try: await interaction.response.defer()
    except: return
    
    nimi = nimi.lower().strip()
    nykyiset = await bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
    if nykyiset >= MAX_CHANNELS:
        return await interaction.followup.send("❌ Raja täynnä.")

    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi},
                                   {"$set": {"nimi": nimi, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.followup.send(f"✅ Seurataan nyt Twitchissä: **{nimi}**")

@bot.tree.command(name="twitch_lista", description="Näytä seuratut Twitch-kanavat")
async def twitch_lista(interaction: discord.Interaction):
    if not interaction.guild: return
    try: await interaction.response.defer()
    except: return
    
    kanavat = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not kanavat: return await interaction.followup.send("Ei seurattuja Twitch-kanavia.")
    
    lista = "\n".join([f"• {k['nimi']}" for k in kanavat])
    await interaction.followup.send(embed=discord.Embed(title="💜 Twitch-lista", description=lista, color=0x9146FF))

@bot.tree.command(name="twitch_poista", description="Poista Twitch-kanava")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_poista(interaction: discord.Interaction, nimi: str):
    if not interaction.guild: return
    await interaction.response.defer()
    res = await bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower().strip()})
    await interaction.followup.send("🗑️ Poistettu." if res.deleted_count else "❓ Ei löytynyt.")

@bot.tree.command(name="twitch_tyhjenna", description="Tyhjennä koko Twitch-lista")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_tyhjenna(interaction: discord.Interaction):
    if not interaction.guild: return
    await bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
    await interaction.response.send_message("🗑️ Kaikki Twitch-kanavat poistettu.", ephemeral=True)

# --- KICK KOMENNOT ---

@bot.tree.command(name="kick_lisaa", description="Lisää Kick-kanava seurantaan")
@app_commands.checks.has_permissions(administrator=True)
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    if not interaction.guild: return
    try: await interaction.response.defer()
    except: return
    
    nimi = nimi.lower().strip()
    nykyiset = await bot.kick_col.count_documents({"guild_id": interaction.guild.id})
    if nykyiset >= MAX_CHANNELS:
        return await interaction.followup.send("❌ Raja täynnä.")

    await bot.kick_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi},
                                 {"$set": {"nimi": nimi, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.followup.send(f"✅ Seurataan nyt Kickissä: **{nimi}**")

@bot.tree.command(name="kick_lista", description="Näytä seuratut Kick-kanavat")
async def kick_lista(interaction: discord.Interaction):
    if not interaction.guild: return
    try: await interaction.response.defer()
    except: return
    
    kanavat = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not kanavat: return await interaction.followup.send("Ei seurattuja Kick-kanavia.")
    
    lista = "\n".join([f"• {k['nimi']}" for k in kanavat])
    await interaction.followup.send(embed=discord.Embed(title="💚 Kick-lista", description=lista, color=0x53fc18))

@bot.tree.command(name="kick_poista", description="Poista Kick-kanava")
@app_commands.checks.has_permissions(administrator=True)
async def kick_poista(interaction: discord.Interaction, nimi: str):
    if not interaction.guild: return
    await interaction.response.defer()
    res = await bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower().strip()})
    await interaction.followup.send("🗑️ Poistettu." if res.deleted_count else "❓ Ei löytynyt.")

@bot.tree.command(name="kick_tyhjenna", description="Tyhjennä koko Kick-lista")
@app_commands.checks.has_permissions(administrator=True)
async def kick_tyhjenna(interaction: discord.Interaction):
    if not interaction.guild: return
    await bot.kick_col.delete_many({"guild_id": interaction.guild.id})
    await interaction.response.send_message("🗑️ Kaikki Kick-kanavat poistettu.", ephemeral=True)

# --- HALLINTA KOMENNOT ---

@bot.tree.command(name="aseta_kanava", description="Valitse ilmoituskanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    if not interaction.guild: return
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

@bot.tree.command(name="aseta_live_rooli", description="Rooli, joka annetaan striimaajille")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_live_rooli(interaction: discord.Interaction, rooli: discord.Role):
    if not interaction.guild: return
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"live_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Live-rooli asetettu: {rooli.name}")

bot.run(DISCORD_TOKEN)
