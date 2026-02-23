import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import os
import time
from motor.motor_asyncio import AsyncIOMotorClient

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TWITCH_ID = os.getenv("TWITCH_ID")
TWITCH_SECRET = os.getenv("TWITCH_SECRET")
MONGO_URL = os.getenv("MONGO_URL")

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
        
        # Twitch token hallinta
        self.twitch_token = None
        self.twitch_token_expires = 0
        
        # Muisti aktiivisille striimeille (Muoto: "guild_id-platform-nimi" -> message_id)
        self.active_streams = {}

    async def setup_hook(self):
        # Alustetaan tietokanta ja web-sessio vasta, kun botin loop on varmasti käynnissä
        self.session = aiohttp.ClientSession()
        self.db_client = AsyncIOMotorClient(MONGO_URL)
        db = self.db_client["terasbot_db"]
        
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        
        await self.tree.sync()
        self.main_loop.start()
        print(f"✅ TeräsBot on valmis ja komennot synkronoitu.")

    async def close(self):
        if self.session: await self.session.close()
        if self.db_client: self.db_client.close()
        await super().close()

    async def hae_twitch_token(self):
        # Palauttaa tallennetun tokenin, jos se on vielä voimassa
        if self.twitch_token and time.time() < self.twitch_token_expires:
            return self.twitch_token
            
        url = "https://id.twitch.tv/oauth2/token"
        params = {"client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"}
        try:
            async with self.session.post(url, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    self.twitch_token = data.get("access_token")
                    # Token vanhenee yleensä 60 päivässä. Puskurina miinustetaan tunti (3600s).
                    self.twitch_token_expires = time.time() + data.get("expires_in", 3600) - 3600
                    return self.twitch_token
        except Exception as e:
            print(f"⚠️ Virhe Twitch-tokenin haussa: {e}")
        return None

bot = TerasBot()

# --- APUFUNKTIOT ---
async def tarkista_kick_api(nimi):
    # Kick käyttää usein Cloudflarea, joten tämä saattaa palauttaa 403.
    url = f"https://kick.com/api/v1/channels/{nimi}"
    try:
        async with bot.session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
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

# --- SLASH-KOMENNOT ---

@bot.tree.command(name="ohje", description="Näyttää TeräsBotin ohjeet ja asetukset.")
async def ohje(interaction: discord.Interaction):
    embed = discord.Embed(title="TeräsBot – Ohjeet", color=0x2ecc71)
    asetukset_teksti = (
        "⚙️ **ASETUKSET (Admin)**\n"
        "`/aseta_kanava #kanava` - Minne ilmoitukset menevät\n"
        "`/aseta_rooli @rooli` - Ketä pingataan (esim. @jäsen)\n"
        "`/aseta_liverooli @rooli` - Rooli, joka annetaan liven ajaksi.\n\n"
    )
    embed.description = asetukset_teksti
    embed.add_field(name="💜 Twitch (Raja 75)", value="`/twitch_lisaa [nimi]`\n`/poista [nimi]`", inline=True)
    embed.add_field(name="💚 Kick (Raja 75)", value="`/kick_lisaa [nimi]`\n`/poista [nimi]`", inline=True)
    embed.add_field(name="📋 Yleiset", value="`/lista` - Näytä seurattavat", inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="aseta_kanava", description="Aseta ilmoituskanava striimeille (Vain Admin).")
@app_commands.default_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Ilmoituskanavaksi asetettu: {kanava.mention}", ephemeral=True)

@bot.tree.command(name="aseta_rooli", description="Aseta pingattava rooli uuden liven alkaessa (Vain Admin).")
@app_commands.default_permissions(administrator=True)
async def aseta_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"ping_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Pingattavaksi rooliksi asetettu: **{rooli.name}**", ephemeral=True)

@bot.tree.command(name="aseta_liverooli", description="Aseta rooli, joka annetaan jäsenelle liven ajaksi (Vain Admin).")
@app_commands.default_permissions(administrator=True)
async def aseta_liverooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild_id}, {"$set": {"live_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Livenä-rooliksi asetettu: **{rooli.name}**", ephemeral=True)

@bot.tree.command(name="twitch_lisaa", description="Lisää Twitch-kanava seurantaan (Raja 75).")
@app_commands.default_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    count = await bot.twitch_col.count_documents({"guild_id": interaction.guild_id})
    if count >= MAX_CHANNELS:
        return await interaction.response.send_message(f"❌ Kanavien raja ({MAX_CHANNELS}) on täynnä!", ephemeral=True)
    
    await bot.twitch_col.update_one({"guild_id": interaction.guild_id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower()}}, upsert=True)
    await interaction.response.send_message(f"💜 Twitch-kanava **{nimi}** lisätty seurantaan!")

@bot.tree.command(name="kick_lisaa", description="Lisää Kick-kanava seurantaan (Raja 75).")
@app_commands.default_permissions(administrator=True)
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    count = await bot.kick_col.count_documents({"guild_id": interaction.guild_id})
    if count >= MAX_CHANNELS:
        return await interaction.response.send_message(f"❌ Kanavien raja ({MAX_CHANNELS}) on täynnä!", ephemeral=True)
        
    await bot.kick_col.update_one({"guild_id": interaction.guild_id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower()}}, upsert=True)
    await interaction.response.send_message(f"💚 Kick-kanava **{nimi}** lisätty seurantaan!")

@bot.tree.command(name="poista", description="Poista seurattava Twitch- tai Kick-kanava (Vain Admin).")
@app_commands.default_permissions(administrator=True)
async def poista(interaction: discord.Interaction, nimi: str):
    nimi_lower = nimi.lower()
    res_t = await bot.twitch_col.delete_one({"guild_id": interaction.guild_id, "nimi": nimi_lower})
    res_k = await bot.kick_col.delete_one({"guild_id": interaction.guild_id, "nimi": nimi_lower})
    
    if res_t.deleted_count > 0 or res_k.deleted_count > 0:
        await interaction.response.send_message(f"🗑️ Kanava **{nimi}** poistettu seurannasta.")
    else:
        await interaction.response.send_message(f"❌ Kanavaa **{nimi}** ei löytynyt listalta.", ephemeral=True)

@bot.tree.command(name="lista", description="Näytä kaikki palvelimen seurattavat kanavat.")
async def lista(interaction: discord.Interaction):
    t_nimet = [doc["nimi"] async for doc in bot.twitch_col.find({"guild_id": interaction.guild_id})]
    k_nimet = [doc["nimi"] async for doc in bot.kick_col.find({"guild_id": interaction.guild_id})]
    
    emb = discord.Embed(title="Seurattavat kanavat", color=0x2ecc71)
    if t_nimet: emb.add_field(name=f"💜 Twitch ({len(t_nimet)}/{MAX_CHANNELS})", value="\n".join(t_nimet), inline=True)
    if k_nimet: emb.add_field(name=f"💚 Kick ({len(k_nimet)}/{MAX_CHANNELS})", value="\n".join(k_nimet), inline=True)
    if not t_nimet and not k_nimet: emb.description = "Ei seurattavia kanavia."
    
    await interaction.response.send_message(embed=emb)

# --- PÄÄLOOPPI (Automaattinen 24/7 Seuranta & Siivous) ---
@tasks.loop(seconds=60)
async def main_loop(bot: TerasBot):
    t_token = await bot.hae_twitch_token()
    
    # Haetaan KAIKKI seurattavat kerralla, jotta ei spämmätä API:a per palvelin
    kaikki_t_docs = await bot.twitch_col.find({}).to_list(length=None)
    kaikki_k_docs = await bot.kick_col.find({}).to_list(length=None)
    
    uniikit_t_nimet = list(set([d["nimi"] for d in kaikki_t_docs]))
    uniikit_k_nimet = list(set([d["nimi"] for d in kaikki_k_docs]))
    
    globaalisti_livessa = {} # "twitch-nimi" -> tiedot

    # 1. TARKISTETAAN TWITCH
    if t_token and uniikit_t_nimet:
        # Twitch API ottaa kerralla vastaan max 100 nimeä (jaetaan osiin, jos yli 100 globaalisti)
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
                                "title": s['title'], "game": s['game_name'], 
                                "url": f"https://twitch.tv/{s['user_login']}", 
                                "img": img, "user": s['user_name'], "color": 0x9146FF
                            }
            except Exception as e: print(f"Twitch API Virhe: {e}")

    # 2. TARKISTETAAN KICK
    for knimi in uniikit_k_nimet:
        res = await tarkista_kick_api(knimi)
        if res["live"]:
            globaalisti_livessa[f"kick-{knimi.lower()}"] = res

    # 3. KÄSITELLÄÄN PALVELINKOHTAISESTI (Ilmoitukset ja siivous)
    for guild in bot.guilds:
        conf = await bot.config_col.find_one({"guild_id": guild.id}) or {}
        
        # Haetaan objektit ID:n perusteella
        chan = guild.get_channel(conf.get("channel_id")) if conf.get("channel_id") else None
        ping_role = guild.get_role(conf.get("ping_role_id")) if conf.get("ping_role_id") else None
        live_role = guild.get_role(conf.get("live_role_id")) if conf.get("live_role_id") else None
        watch_role = discord.utils.get(guild.roles, name=TARGET_ROLE_NAME)
        
        # Mitä kanavia tämä kyseinen palvelin seuraa?
        palvelimen_seurattavat = [f"twitch-{d['nimi']}" for d in kaikki_t_docs if d["guild_id"] == guild.id] + \
                                 [f"kick-{d['nimi']}" for d in kaikki_k_docs if d["guild_id"] == guild.id]

        palvelimella_livessa_nyt = []

        # Käydään läpi kaikki tämän palvelimen seuraamat alustat
        for key in palvelimen_seurattavat:
            if key in globaalisti_livessa:
                palvelimella_livessa_nyt.append(key)
                stream_id = f"{guild.id}-{key}" # Uniikki ID tälle striimille tällä palvelimella
                
                # UUSI STRIIMI: Lähetetään ilmoitus, jos sitä ei ole jo lähetetty
                if stream_id not in bot.active_streams and chan:
                    info = globaalisti_livessa[key]
                    emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                    emb.set_author(name=f"{info['user']} on livenä!")
                    emb.add_field(name="Peli", value=info["game"] or "Striimi")
                    if info.get("img"): emb.set_image(url=info["img"])
                    
                    ping_text = ping_role.mention if ping_role else ""
                    try:
                        msg = await chan.send(content=f"{ping_text} **{info['user']}** aloitti striimin!", embed=emb)
                        bot.active_streams[stream_id] = msg.id
                    except discord.Forbidden: pass # Botti ei saa kirjoittaa kanavalle

        # Discord Streaming -status (Palvelimen omat jäsenet)
        if watch_role:
            for m in watch_role.members:
                is_streaming = False
                for act in m.activities:
                    if isinstance(act, discord.Streaming):
                        is_streaming = True
                        discord_key = f"discord-{m.id}"
                        palvelimella_livessa_nyt.append(discord_key)
                        stream_id = f"{guild.id}-{discord_key}"
                        
                        if stream_id not in bot.active_streams and chan:
                            img = ""
                            if act.assets and act.assets.get('large_image', '').startswith("twitch:"):
                                user = act.assets.get('large_image').replace('twitch:', '')
                                img = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{user}-1280x720.jpg"
                            
                            emb = discord.Embed(title=act.name, url=act.url, color=0x9146FF)
                            emb.set_author(name=f"{m.display_name} on livenä!")
                            emb.add_field(name="Peli", value=act.game or "Striimi")
                            if img: emb.set_image(url=img)
                            
                            ping_text = ping_role.mention if ping_role else ""
                            try:
                                msg = await chan.send(content=f"{ping_text} **{m.display_name}** aloitti striimin!", embed=emb)
                                bot.active_streams[stream_id] = msg.id
                            except: pass

                # Livenä-roolin antaminen/poisto
                if live_role:
                    try:
                        if is_streaming and live_role not in m.roles:
                            await m.add_roles(live_role)
                        elif not is_streaming and live_role in m.roles:
                            await m.remove_roles(live_role)
                    except discord.Forbidden: pass # Botin rooli ei ole tarpeeksi korkealla

        # AUTOMAATTINEN SIIVOUS: Etsitään vanhat viestit tältä palvelimelta
        poistettavat = []
        for a_key, msg_id in bot.active_streams.items():
            if a_key.startswith(f"{guild.id}-"):
                # Esim: "12345-twitch-esimerkki" -> otetaan loppuosa "twitch-esimerkki"
                plat_key = a_key.split("-", 1)[1] 
                if plat_key not in palvelimella_livessa_nyt:
                    poistettavat.append((a_key, msg_id))

        for a_key, msg_id in poistettavat:
            try:
                if chan:
                    old_msg = await chan.fetch_message(msg_id)
                    await old_msg.delete()
            except: pass
            finally:
                bot.active_streams.pop(a_key, None)

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
