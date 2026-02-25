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
                            "url": f"https://twitch.tv/{s['user_login']}", "img": img, "color": 0x9146FF,
                            "user_login": s['user_login'].lower()
                        }

        for knimi in uniikit_k_nimet:
            res = await tarkista_kick_api(knimi)
            if res["live"]: globaalisti_livessa[f"kick-{knimi.lower()}"] = res

        for guild in self.guilds:
            conf = await self.config_col.find_one({"guild_id": guild.id}) or {}
            chan = guild.get_channel(conf.get("channel_id"))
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
        "`/aseta_live_rooli @rooli` - Automaattinen live-rooli.\n"
        "`/aseta_tervetuloa #kanava` - Tervetulokanava."
    ), inline=False)
    embed.add_field(name="➕ Seurannan lisääminen", value=(
        "`/twitch_lisaa [nimi]` - Yksi Twitch-kanava.\n"
        "`/twitch_massalisaa [nimet]` - Useita nimiä (erota välilyönnillä).\n"
        "`/kick_lisaa [nimi]` - Kick-kanava."
    ), inline=False)
    embed.add_field(name="📋 Hallinta", value=(
        "`/twitch_lista` | `/kick_lista` - Näytä seuratut.\n"
        "`/poista [nimi]` - Lopeta seuranta.\n"
        "`/nollaa` - Tyhjennä kaikki asetukset."
    ), inline=False)
    await interaction.followup.send(embed=embed)

@bot.tree.command(name="aseta_live_rooli", description="Valitse rooli, joka annetaan striimaajille automaattisesti")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_live_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await interaction.response.defer(ephemeral=True)
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"live_role_id": rooli.id}}, upsert=True)
    await interaction.followup.send(f"✅ Automaattiseksi live-rooliksi asetettu: {rooli.name}")

@bot.tree.command(name="twitch_massalisaa", description="Lisää useita Twitch-kanavia kerralla")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_massalisaa(interaction: discord.Interaction, nimet: str):
    await interaction.response.defer()
    nimilista = nimet.replace(",", " ").split()
    lisatyt = 0
    nykyiset = await bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
    for nimi in nimilista:
        nimi = nimi.strip().lower()
        if not nimi: continue
        if (nykyiset + lisatyt) < MAX_CHANNELS:
            await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi},
                {"$set": {"nimi": nimi, "guild_id": interaction.guild.id}}, upsert=True)
            lisatyt += 1
    await interaction.followup.send(f"✅ Lisätty {lisatyt} kanavaa. Raja: {MAX_CHANNELS}")

@bot.tree.command(name="twitch_lista", description="Näytä seuratut Twitch-kanavat")
async def twitch_lista(interaction: discord.Interaction):
    await interaction.response.defer()
    kanavat = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not kanavat: return await interaction.followup.send("Ei seurattuja Twitch-kanavia.")
    lista = "\n".join([f"• {k['nimi']}" for k in kanavat])
    emb = discord.Embed(title="💜 Seuratut Twitch-kanavat", description=lista, color=0x9146FF)
    emb.set_footer(text=f"Käytössä: {len(kanavat)}/{MAX_CHANNELS}")
    await interaction.followup.send(embed=emb)

@bot.tree.command(name="kick_lista", description="Näytä seuratut Kick-kanavat")
async def kick_lista(interaction: discord.Interaction):
    await interaction.response.defer()
    kanavat = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(length=None)
    if not kanavat: return await interaction.followup.send("Ei seurattuja Kick-kanavia.")
    lista = "\n".join([f"• {k['nimi']}" for k in kanavat])
    emb = discord.Embed(title="💚 Seuratut Kick-kanavat", description=lista, color=0x53fc18)
    emb.set_footer(text=f"Käytössä: {len(kanavat)}/{MAX_CHANNELS}")
    await interaction.followup.send(embed=emb)

@bot.tree.command(name="aseta_kanava", description="Valitse ilmoituskanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await interaction.response.defer(ephemeral=True)
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.followup.send(f"✅ Ilmoituskanava: {kanava.mention}")

@bot.tree.command(name="aseta_rooli", description="Valitse pingattava rooli")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await interaction.response.defer(ephemeral=True)
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"ping_role_id": rooli.id}}, upsert=True)
    await interaction.followup.send(f"✅ Ping-rooli: {rooli.name}")

@bot.tree.command(name="aseta_tervetuloa", description="Valitse tervetulokanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_tervetuloa(interaction: discord.Interaction, kanava: discord.TextChannel):
    await interaction.response.defer(ephemeral=True)
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
    await interaction.followup.send(f"✅ Tervetulokanava: {kanava.mention}")

@bot.tree.command(name="nollaa", description="TYHJENNÄ KAIKKI")
@app_commands.checks.has_permissions(administrator=True)
async def nollaa(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    gid = interaction.guild.id
    await bot.config_col.delete_many({"guild_id": gid})
    await bot.twitch_col.delete_many({"guild_id": gid})
    await bot.kick_col.delete_many({"guild_id": gid})
    await bot.sent_alerts_col.delete_many({"guild_id": gid})
    await interaction.followup.send("⚠️ Palvelimen tiedot nollattu.")

@bot.tree.command(name="twitch_lisaa", description="Lisää Twitch-kanava")
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    await interaction.response.defer()
    count = await bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
    if count >= MAX_CHANNELS: return await interaction.followup.send("❌ Raja täynnä!")
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()},
        {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.followup.send(f"💜 Seurataan: **{nimi}** ({count+1}/{MAX_CHANNELS})")

@bot.tree.command(name="kick_lisaa", description="Lisää Kick-kanava")
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    await interaction.response.defer()
    count = await bot.kick_col.count_documents({"guild_id": interaction.guild.id})
    if count >= MAX_CHANNELS: return await interaction.followup.send("❌ Raja täynnä!")
    await bot.kick_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()},
        {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.followup.send(f"💚 Seurataan: **{nimi}** ({count+1}/{MAX_CHANNELS})")

@bot.tree.command(name="poista", description="Lopeta seuranta")
async def poista(interaction: discord.Interaction, nimi: str):
    await interaction.response.defer()
    nimi = nimi.lower()
    t = await bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi})
    k = await bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi})
    if t.deleted_count > 0 or k.deleted_count > 0:
        await interaction.followup.send(f"🗑️ Poistettu: **{nimi}**")
    else:
        await interaction.followup.send(f"❓ Ei löytynyt: **{nimi}**")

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
            emb = discord.Embed(title=f"Tervetuloa {member.name}!", color=0x2ecc71,
                description=f"Hienoa saada sinut mukaan **{member.guild.name}** -palvelimelle!")
            avatar = member.avatar.url if member.avatar else member.default_avatar.url
            emb.set_thumbnail(url=avatar)
            emb.set_footer(text=f"Jäsen nro: {member.guild.member_count}")
            try: await channel.send(embed=emb)
            except: pass

bot.run(DISCORD_TOKEN)
