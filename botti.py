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
            url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in uniikit_t_nimet])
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
            if res["live"]: globaalisti_livessa[f"kick-{knimi.lower()}"] = res

        for guild in self.guilds:
            conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
            chan = guild.get_channel(conf.get("channel_id"))
            if not chan: continue

            palvelimen_kanavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]
            
            for key in palvelimen_kanavat:
                stream_id = f"{guild.id}-{key}"
                
                if key in globaalisti_livessa:
                    ilmoitettu = await self.sent_alerts_col.find_one({"stream_key": stream_id})
                    if not ilmoitettu:
                        info = globaalisti_livessa[key]
                        emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                        emb.set_author(name=f"{info['user']} on nyt livenä!")
                        if info.get("game"): emb.add_field(name="Peli", value=info["game"], inline=True)
                        emb.set_footer(text=f"TeräsBot | Raja: {MAX_CHANNELS} kanavaa")
                        if info.get("img"): emb.set_image(url=info["img"])
                        content = f"<@&{conf['ping_role_id']}>" if conf.get("ping_role_id") else ""
                        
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
                        try:
                            msg_chan = self.get_channel(ilmoitettu["channel_id"])
                            if msg_chan:
                                vanha_viesti = await msg_chan.fetch_message(ilmoitettu["msg_id"])
                                await vanha_viesti.delete()
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})

bot = TerasBot()

# --- KOMENNOT ---

@bot.tree.command(name="ohje", description="Näytä botin käyttöohjeet")
async def ohje(interaction: discord.Interaction):
    try:
        await interaction.response.defer()
    except: return

    embed = discord.Embed(title="🤖 Teräsbot - Käyttöohjeet", color=0x3498db)
    embed.description = f"Tässä on komennot botin käyttöön. Palvelinkohtainen raja on **{MAX_CHANNELS} kanavaa**."
    
    embed.add_field(name="⚙️ Asetukset (Admin)", value=(
        "`/aseta_kanava #kanava` - Valitse ilmoituskanava.\n"
        "`/aseta_rooli @rooli` - Valitse pingattava rooli.\n"
        "`/aseta_tervetuloa #kanava` - Valitse kanava tervetuloviesteille."
    ), inline=False)
    
    embed.add_field(name="➕ Seurannan lisääminen", value=(
        "`/twitch_lisaa [nimi]` - Lisää yksi Twitch-kanava.\n"
        "`/twitch_massalisaa [nimet]` - Lisää useita nimiä (erota välilyönnillä).\n"
        "`/kick_lisaa [nimi]` - Lisää Kick-seuranta.\n"
        "`/rooli_seuranta @rooli` - Tuo roolin jäsenet seurantaan."
    ), inline=False)
    
    embed.add_field(name="📋 Listat ja hallinta", value=(
        f"`/twitch_lista` - Näytä Twitch-kanavat.\n"
        f"`/kick_lista` - Näytä Kick-kanavat.\n"
        "`/poista [nimi]` - Lopeta kanavan seuranta.\n"
        "`/nollaa` - Tyhjennä kaikki asetukset."
    ), inline=False)
    
    embed.set_footer(text=f"TeräsBot | Yhteisseuranta raja: {MAX_CHANNELS} per palvelin")
    try:
        await interaction.followup.send(embed=embed)
    except: pass

@bot.tree.command(name="twitch_massalisaa", description="Lisää useita Twitch-kanavia kerralla (erota välilyönnillä)")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_massalisaa(interaction: discord.Interaction, nimet: str):
    await interaction.response.defer()
    nimilista = nimet.replace(",", " ").split()
    lisatyt = []
    
    nykyiset = await bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
    
    for nimi in nimilista:
        nimi = nimi.strip().lower()
        if not nimi: continue
        
        if (nykyiset + len(lisatyt)) < MAX_CHANNELS:
            await bot.twitch_col.update_one(
                {"guild_id": interaction.guild.id, "nimi": nimi},
                {"$set": {"nimi": nimi, "guild_id": interaction.guild.id}}, 
                upsert=True
            )
            lisatyt.append(nimi)
        else:
            break

    vastaus = f"✅ Lisätty {len(lisatyt)} kanavaa seurantaan."
    if len(lisatyt) < len(nimilista):
        vastaus += f"\n⚠️ Raja ({MAX_CHANNELS}) tuli vastaan."
    
    await interaction.followup.send(vastaus)

@bot.tree.command(name="twitch_lista", description="Näytä kaikki seuratut Twitch-kanavat")
async def twitch_lista(interaction: discord.Interaction):
    await interaction.response.defer()
    kanavat = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    count = len(kanavat)
    
    if not kanavat:
        return await interaction.followup.send("Palvelimella ei ole seurattuja Twitch-kanavia.")
    
    lista = "\n".join([f"• {k['nimi']}" for k in kanavat])
    embed = discord.Embed(title="💜 Seuratut Twitch-kanavat", description=lista, color=0x9146FF)
    embed.set_footer(text=f"Käytössä: {count}/{MAX_CHANNELS} seurantaa")
    await interaction.followup.send(embed=embed)

@bot.tree.command(name="kick_lista", description="Näytä kaikki seuratut Kick-kanavat")
async def kick_lista(interaction: discord.Interaction):
    await interaction.response.defer()
    kanavat = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    count = len(kanavat)
    
    if not kanavat:
        return await interaction.followup.send("Palvelimella ei ole seurattuja Kick-kanavia.")
    
    lista = "\n".join([f"• {k['nimi']}" for k in kanavat])
    embed = discord.Embed(title="💚 Seuratut Kick-kanavat", description=lista, color=0x53fc18)
    embed.set_footer(text=f"Käytössä: {count}/{MAX_CHANNELS} seurantaa")
    await interaction.followup.send(embed=embed)

@bot.tree.command(name="aseta_kanava", description="Valitse ilmoituskanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await interaction.response.defer(ephemeral=True)
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.followup.send(f"✅ Ilmoitukset ohjattu kanavalle: {kanava.mention}")

@bot.tree.command(name="aseta_rooli", description="Valitse pingattava rooli")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await interaction.response.defer(ephemeral=True)
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"ping_role_id": rooli.id}}, upsert=True)
    await interaction.followup.send(f"✅ Ping-rooliksi asetettu: {rooli.name}")

@bot.tree.command(name="aseta_tervetuloa", description="Valitse kanava tervetuloviesteille")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_tervetuloa(interaction: discord.Interaction, kanava: discord.TextChannel):
    await interaction.response.defer(ephemeral=True)
    await bot.config_col.update_one(
        {"guild_id": interaction.guild.id}, 
        {"$set": {"welcome_channel_id": kanava.id}}, 
        upsert=True
    )
    await interaction.followup.send(f"✅ Tervetuloviestit ohjattu kanavalle: {kanava.mention}")

@bot.tree.command(name="nollaa", description="TYHJENNÄ KAIKKI palvelimen tiedot")
@app_commands.checks.has_permissions(administrator=True)
async def nollaa(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    gid = interaction.guild.id
    await bot.config_col.delete_many({"guild_id": gid})
    await bot.twitch_col.delete_many({"guild_id": gid})
    await bot.kick_col.delete_many({"guild_id": gid})
    await bot.sent_alerts_col.delete_many({"guild_id": gid})
    await interaction.followup.send("⚠️ Kaikki palvelimen asetukset ja seurantalistat on tyhjennetty.")

@bot.tree.command(name="twitch_lisaa", description="Lisää Twitch-kanava seurantaan")
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    await interaction.response.defer()
    count = await bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
    if count >= MAX_CHANNELS: 
        return await interaction.followup.send(f"❌ Raja {MAX_CHANNELS} täynnä!")
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()},
        {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.followup.send(f"💜 Seurataan nyt Twitch-kanavaa: **{nimi}** ({count+1}/{MAX_CHANNELS})")

@bot.tree.command(name="kick_lisaa", description="Lisää Kick-kanava seurantaan")
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    await interaction.response.defer()
    count = await bot.kick_col.count_documents({"guild_id": interaction.guild.id})
    if count >= MAX_CHANNELS: 
        return await interaction.followup.send(f"❌ Raja {MAX_CHANNELS} täynnä!")
    await bot.kick_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()},
        {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.followup.send(f"💚 Seurataan nyt Kick-kanavaa: **{nimi}** ({count+1}/{MAX_CHANNELS})")

@bot.tree.command(name="rooli_seuranta", description="Lisää koko roolin jäsenet Twitch-seurantaan")
@app_commands.checks.has_permissions(administrator=True)
async def rooli_seuranta(interaction: discord.Interaction, rooli: discord.Role):
    try:
        await interaction.response.defer()
    except discord.errors.NotFound:
        return

    lisatyt = 0
    for member in rooli.members:
        tnimi = None
        for act in member.activities:
            if isinstance(act, discord.Streaming) and act.platform == "Twitch":
                if act.url:
                    tnimi = act.url.split("/")[-1].lower()
                    break
        if tnimi:
            count = await bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
            if count < MAX_CHANNELS:
                await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": tnimi},
                    {"$set": {"nimi": tnimi, "guild_id": interaction.guild.id}}, upsert=True)
                lisatyt += 1
            else: break
    try:
        await interaction.followup.send(f"✅ Rooliseuranta valmis! Lisätty {lisatyt} kanavaa. Raja: {MAX_CHANNELS}")
    except: pass

@bot.tree.command(name="poista", description="Lopeta kanavan seuranta")
async def poista(interaction: discord.Interaction, nimi: str):
    await interaction.response.defer()
    nimi = nimi.lower()
    t = await bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi})
    k = await bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi})
    if t.deleted_count > 0 or k.deleted_count > 0:
        await interaction.followup.send(f"🗑️ Poistettu seurannasta: **{nimi}**")
    else:
        await interaction.followup.send(f"❓ Kanavaa **{nimi}** ei löytynyt listalta.")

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

@bot.event
async def on_member_join(member):
    conf = await bot.config_col.find_one({"guild_id": member.guild.id})
    if conf and conf.get("welcome_channel_id"):
        channel = member.guild.get_channel(conf["welcome_channel_id"])
        if channel:
            embed = discord.Embed(
                title=f"Tervetuloa {member.name}!", 
                color=0x2ecc71,
                description=f"Hienoa saada sinut mukaan **{member.guild.name}** -palvelimelle!"
            )
            avatar_url = member.avatar.url if member.avatar else member.default_avatar.url
            embed.set_thumbnail(url=avatar_url)
            embed.set_footer(text=f"Jäsen nro: {member.guild.member_count}")
            try:
                await channel.send(embed=embed)
            except: pass

bot.run(DISCORD_TOKEN)
