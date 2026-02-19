import discord
from discord.ext import commands, tasks
import aiohttp, datetime, os, asyncio
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from flask import Flask
from threading import Thread

# ==========================================
# 1. ASETUKSET JA ALUSTUS
# ==========================================
load_dotenv()

intents = discord.Intents.default()
intents.message_content = True
intents.members = True 
intents.presences = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Tietokantayhteys
mongo_url = os.getenv("MONGO_URL")
if not mongo_url:
    print("❌ VIRHE: MONGO_URL puuttuu!")
db = AsyncIOMotorClient(mongo_url)["twitch_botti_db"]
asetukset_col, tilat_col = db["asetukset"], db["tilat"]

bot.twitch_state = {"token": None, "vanhenee": None}

# --- KEEP-ALIVE PALVELIN (Render) ---
app = Flask('')
@app.route('/')
def home(): return "Botti on hengissä!", 200

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

# ==========================================
# 2. APUFUNKTIOT
# ==========================================
async def loki(ctx, viesti, tyyppi="info"):
    vari = 0x9b59b6 if tyyppi == "info" else 0xe74c3c
    alku = "ℹ️" if tyyppi == "info" else "⚠️"
    print(f"[{tyyppi.upper()}] {viesti}")
    if ctx:
        await ctx.send(f"{alku} **Loki:** {viesti}")

async def hae_uusi_twitch_token(session):
    nyky = datetime.datetime.now()
    if bot.twitch_state["token"] and nyky < bot.twitch_state["vanhenee"]:
        return bot.twitch_state["token"]
    
    url = "https://id.twitch.tv/oauth2/token"
    params = {
        "client_id": os.getenv("TWITCH_ID"), 
        "client_secret": os.getenv("TWITCH_SECRET"), 
        "grant_type": "client_credentials"
    }
    
    async with session.post(url, data=params) as res:
        if res.status == 200:
            data = await res.json()
            bot.twitch_state.update({
                "token": data["access_token"], 
                "vanhenee": nyky + datetime.timedelta(seconds=data["expires_in"] - 60)
            })
            return data["access_token"]
    return None

# ==========================================
# 3. KOMENNOT
# ==========================================
@bot.command()
async def aseta_rooli(ctx, role: discord.Role):
    if not ctx.author.guild_permissions.administrator: return
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"rooli_id": role.id}}, upsert=True)
    await ctx.send(f"✅ Ilmoitusrooli asetettu: **{role.name}**")

async def lisaa_seuranta(ctx, nimi, tyyppi, yt_id=None):
    if not ctx.author.guild_permissions.administrator: return
    # PUHDISTUS: Poistetaan @-merkki nimen alusta automaattisesti
    puhdas_nimi = nimi.lower().lstrip('@')
    
    uusi = {
        "nimi": puhdas_nimi, 
        "discord_id": ctx.author.id, 
        "kanava_id": ctx.channel.id, 
        "tyyppi": tyyppi
    }
    if yt_id: uusi["yt_id"] = yt_id
    
    await asetukset_col.update_one({"_id": ctx.guild.id}, {"$addToSet": {"seurattavat": uusi}}, upsert=True)
    await ctx.send(f"✅ {tyyppi.capitalize()} **{puhdas_nimi}** lisätty kanavalle {ctx.channel.mention}!")
    await loki(ctx, f"Seuranta aloitettu: {puhdas_nimi} ({tyyppi})")

@bot.command()
async def twitch_lisaa(ctx, n): await lisaa_seuranta(ctx, n, "twitch")

@bot.command()
async def poista(ctx, *, haku):
    if not ctx.author.guild_permissions.administrator: return
    doc = await asetukset_col.find_one({"_id": ctx.guild.id})
    if doc:
        uudet = [s for s in doc.get("seurattavat", []) if haku.lower() not in s["nimi"].lower()]
        await asetukset_col.update_one({"_id": ctx.guild.id}, {"$set": {"seurattavat": uudet}})
        await ctx.send(f"🗑️ **{haku}** poistettu seurannasta.")

# ==========================================
# 4. TARKISTUSLOOPPI (KORJATTU LOGIIKKA)
# ==========================================
@tasks.loop(seconds=60)
async def tarkistuskierros():
    async with aiohttp.ClientSession() as session:
        async for server in asetukset_col.find({}):
            guild = bot.get_guild(server["_id"])
            if not guild: continue
            
            role_id = server.get("rooli_id")
            role = guild.get_role(role_id) if role_id else None

            for s in server.get("seurattavat", []):
                try:
                    tid = f"{guild.id}_{s.get('yt_id', s['nimi'])}"
                    tdoc = await tilat_col.find_one({"_id": tid})
                    oli_live = (tdoc or {}).get("live", False)
                    on_live, ldata = False, {}

                    # --- Twitch Tarkistus ---
                    if s["tyyppi"] == "twitch":
                        tk = await hae_uusi_twitch_token(session)
                        if tk:
                            url = f"https://api.twitch.tv/helix/streams?user_login={s['nimi']}"
                            headers = {"Client-ID": os.getenv("TWITCH_ID"), "Authorization": f"Bearer {tk}"}
                            async with session.get(url, headers=headers) as r:
                                if r.status == 200:
                                    d = await r.json()
                                    if d.get("data"):
                                        st = d["data"][0]
                                        on_live = True
                                        ldata = {
                                            "t": st["title"], 
                                            "u": f"https://twitch.tv/{s['nimi']}", 
                                            "i": st["thumbnail_url"].replace("{width}", "1280").replace("{height}", "720")
                                        }

                    # --- Liven alkaminen ---
                    if on_live and not oli_live:
                        # Haetaan kanava (get_channel tai fetch_channel jos välimuisti tyhjä)
                        kanava = bot.get_channel(s["kanava_id"]) or await bot.fetch_channel(s["kanava_id"])
                        if kanava:
                            embed = discord.Embed(title=ldata["t"], url=ldata["u"], color=0x6441a5, timestamp=datetime.datetime.now())
                            embed.set_image(url=f"{ldata['i']}?t={datetime.datetime.now().timestamp()}") # Estää vanhan kuvan näkymisen
                            embed.set_author(name=f"{s['nimi']} on livenä!", icon_url=bot.user.display_avatar.url)
                            
                            msg_content = f"🔴 **{s['nimi']}** on nyt livenä!"
                            if role: msg_content += f" {role.mention}"
                            
                            lahetetty_viesti = await kanava.send(content=msg_content, embed=embed)
                            
                            # Tallennetaan live-tila ja viesti-ID
                            await tilat_col.update_one({"_id": tid}, {"$set": {"live": True, "viesti_id": lahetetty_viesti.id}}, upsert=True)
                            
                            # Roolin lisäys striimaajalle
                            member = guild.get_member(s.get("discord_id"))
                            if member and role:
                                try: await member.add_roles(role)
                                except Exception as re: print(f"Roolivirhe: {re}")

                    # --- Liven loppuminen ---
                    elif not on_live and oli_live:
                        if tdoc and tdoc.get("viesti_id"):
                            kanava = bot.get_channel(s["kanava_id"]) or await bot.fetch_channel(s["kanava_id"])
                            try:
                                vanha_viesti = await kanava.fetch_message(tdoc["viesti_id"])
                                await vanha_viesti.delete()
                            except: pass # Viesti jo poistettu
                        
                        await tilat_col.update_one({"_id": tid}, {"$set": {"live": False}, "$unset": {"viesti_id": ""}}, upsert=True)
                        
                        # Roolin poisto
                        member = guild.get_member(s.get("discord_id"))
                        if member and role:
                            try: await member.remove_roles(role)
                            except: pass

                except Exception as e:
                    print(f"⚠️ Virhe silmukassa ({s.get('nimi')}): {e}")

@bot.event
async def on_ready():
    print(f"✅ Botti VALMIS: {bot.user}")
    if not tarkistuskierros.is_running(): 
        tarkistuskierros.start()
    await bot.change_presence(activity=discord.Game(name="!ohje"))

# ==========================================
# KÄYNNISTYS
# ==========================================
if __name__ == "__main__":
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()
    
    token = os.getenv("DISCORD_TOKEN")
    if token:
        bot.run(token)
    else:
        print("❌ DISCORD_TOKEN PUUTTUU!")
