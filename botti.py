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

def laske_kesto(aloitusaika):
    if not aloitusaika: return "0min"
    kulunut = time.time() - aloitusaika
    t = int(kulunut // 3600)
    m = int((kulunut % 3600) // 60)
    return f"{t}h {m}min" if t > 0 else f"{m}min"

# --- NAPPIEN NÄKYMÄ ---
class WelcomeView(discord.ui.View):
    def __init__(self, member_role_id=None, streamer_role_id=None):
        super().__init__(timeout=None)
        self.member_role_id = member_role_id
        self.streamer_role_id = streamer_role_id

    @discord.ui.button(label="Ota Jäsen-rooli ✨", style=discord.ButtonStyle.green, custom_id="role_member")
    async def member_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.member_role_id:
            return await interaction.response.send_message("❌ Jäsen-roolia ei ole määritetty.", ephemeral=True)
        role = interaction.guild.get_role(self.member_role_id)
        if not role:
            return await interaction.response.send_message("❌ Roolia ei löydy palvelimelta.", ephemeral=True)
            
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"✅ Rooli **{role.name}** poistettu.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"✅ Sinulle on annettu rooli: **{role.name}**!", ephemeral=True)

    @discord.ui.button(label="Ota Striimaaja-rooli 🎥", style=discord.ButtonStyle.blurple, custom_id="role_streamer")
    async def streamer_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.streamer_role_id:
            return await interaction.response.send_message("❌ Striimaaja-roolia ei ole määritetty.", ephemeral=True)
        role = interaction.guild.get_role(self.streamer_role_id)
        if not role:
            return await interaction.response.send_message("❌ Roolia ei löydy palvelimelta.", ephemeral=True)
            
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"✅ Rooli **{role.name}** poistettu.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"✅ Sinulle on annettu rooli: **{role.name}**!", ephemeral=True)

# --- BOTTI LUOKKA (Nyt AutoShardedBot skaalautuvuutta varten) ---
class TerasBot(commands.AutoShardedBot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.session = None
        self.db_client = None
        self.twitch_token = None
        self.twitch_token_expires = 0

    async def setup_hook(self):
        if self.session is None: self.session = aiohttp.ClientSession()
        if self.db_client is None: self.db_client = AsyncIOMotorClient(MONGO_URL)
        
        db = self.db_client["terasbot_db"]
        self.config_col = db["server_config"]
        self.twitch_col = db["twitch_channels"]
        self.kick_col = db["kick_channels"]
        self.sent_alerts_col = db["sent_alerts"]
        
        self.add_view(WelcomeView())
        
        logger.info("Synkronoidaan Slash-komennot...")
        await self.tree.sync()
        logger.info("Synkronointi valmis!")
        
        if not self.main_loop.is_running(): 
            self.main_loop.start()
        
        app = web.Application()
        app.add_routes([web.get('/', lambda r: web.json_response({"status": "online"}))])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', PORT).start()

    async def on_guild_remove(self, guild):
        """Siivoaa tietokannan automaattisesti, kun botti poistetaan palvelimelta"""
        logger.info(f"Poistuttiin palvelimelta: {guild.name} ({guild.id}). Siivotaan tiedot...")
        if self.db_client:
            await self.config_col.delete_one({"guild_id": guild.id})
            await self.twitch_col.delete_many({"guild_id": guild.id})
            await self.kick_col.delete_many({"guild_id": guild.id})
            await self.sent_alerts_col.delete_many({"stream_key": {"$regex": f"^{guild.id}-"}})

    async def on_member_join(self, member):
        conf = await self.config_col.find_one({"guild_id": member.guild.id})
        if conf and conf.get("welcome_channel_id"):
            chan = member.guild.get_channel(conf["welcome_channel_id"])
            if chan:
                embed = discord.Embed(
                    title=f"👋 Tervetuloa, {member.name}!",
                    description=f"Kiva saada sinut mukaan **{member.guild.name}** -palvelimelle! ✨\n\nOlet palvelimen **{member.guild.member_count}.** jäsen.",
                    color=0x3498db,
                    timestamp=discord.utils.utcnow()
                )
                if member.display_avatar:
                    embed.set_thumbnail(url=member.display_avatar.url)
                
                view = WelcomeView(conf.get("member_role_id"), conf.get("streamer_role_id"))
                try: await chan.send(content=member.mention, embed=embed, view=view)
                except: pass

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

    @tasks.loop(seconds=60)
    async def main_loop(self):
        try:
            t_token = await self.hae_twitch_token()
            t_docs = await self.twitch_col.find({}).to_list(None)
            k_docs = await self.kick_col.find({}).to_list(None)
            
            nyt_livessa = {}
            # Yhdistetään ja poistetaan tuplat, jotta säästetään Twitch API kutsuja
            u_t = list(set([d["nimi"] for d in t_docs]))
            if t_token and u_t:
                # Käsitellään 100 kerrallaan (Twitch APIn maksimi)
                for i in range(0, len(u_t), 100):
                    url = "https://api.twitch.tv/helix/streams?" + "&".join([f"user_login={n}" for n in u_t[i:i+100]])
                    headers = {"Client-ID": TWITCH_ID, "Authorization": f"Bearer {t_token}"}
                    async with self.session.get(url, headers=headers) as r:
                        if r.status == 200:
                            for s in (await r.json()).get("data", []):
                                nyt_livessa[f"twitch-{s['user_login'].lower()}"] = {
                                    "title": s['title'], "user": s['user_name'], "login": s['user_login'],
                                    "game": s['game_name'], "url": f"https://twitch.tv/{s['user_login']}",
                                    "img": s['thumbnail_url'].replace('{width}x{height}', '1280x720'), "color": 0x9146FF
                                }

            for knimi in list(set([d["nimi"] for d in k_docs])):
                res = await tarkista_kick_api(knimi)
                if res.get("live"): nyt_livessa[f"kick-{knimi.lower()}"] = res
                await asyncio.sleep(0.5)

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
                            emb.set_author(name=f"{info['user']} on livenä!")
                            emb.add_field(name="Peli", value=info["game"], inline=True)
                            emb.add_field(name="Kesto", value="0min", inline=True)
                            emb.set_image(url=info["img"])
                            p_id = conf.get('ping_role_id')
                            msg = await chan.send(content=f"<@&{p_id}>" if p_id else "", embed=emb)
                            await self.sent_alerts_col.update_one({"stream_key": stream_id}, {"$set": {"msg_id": msg.id, "aloitusaika": time.time()}}, upsert=True)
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
                        try:
                            v = await chan.fetch_message(ilmoitettu["msg_id"])
                            e = v.embeds[0]
                            e.color = discord.Color.dark_grey()
                            e.set_image(url=None)
                            e.set_author(name=f"{e.author.name.split(' on ')[0]} - Loppu.")
                            await v.edit(content=f"🏁 *Striimi päättyi. Kesto: {kesto}*", embed=e)
                        except: pass
                        await self.sent_alerts_col.delete_one({"stream_key": stream_id})
                    await asyncio.sleep(0.05) # Estää rate limitit isoilla palvelinmäärillä
        except Exception as e: logger.error(f"Virhe loopissa: {e}")

bot = TerasBot()

# --- APUFUNKTIOT ---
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
    emb.description = "Tässä on komennot botin käyttöön. Toimii joka palvelimella erikseen!"
    emb.add_field(name="⚙️ Asetukset (Admin)", value="`/aseta_kanava`, `/aseta_rooli`, `/aseta_tervetuloa`, `/aseta_jasenrooli`, `/aseta_striimaajarooli`", inline=False)
    emb.add_field(name="➕ Seuranta", value="`/twitch_lisaa`, `/twitch_massalisaa`, `/kick_lisaa`", inline=False)
    emb.add_field(name="📋 Hallinta", value="`/twitch_lista`, `/kick_lista`, `/poista`, `/nollaa`", inline=False)
    await interaction.response.send_message(embed=emb)

@bot.tree.command(name="aseta_kanava", description="Mihin striimi-ilmoitukset lähetetään")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Ilmoituskanava asetettu: {kanava.mention}")

@bot.tree.command(name="aseta_tervetuloa", description="Mihin tervetuloviestit lähetetään")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_tervetuloa(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

@bot.tree.command(name="aseta_jasenrooli", description="Rooli, jonka Jäsen-nappi antaa")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_jasenrooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

@bot.tree.command(name="aseta_striimaajarooli", description="Rooli, jonka Striimaaja-nappi antaa")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_striimaajarooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**")

@bot.tree.command(name="twitch_lisaa", description="Lisää yksi Twitch-kanava seurantaan")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Twitch lisätty: {nimi}")

@bot.tree.command(name="twitch_massalisaa", description="Lisää useita Twitch-kanavia kerralla (erota välilyönnillä)")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_massalisaa(interaction: discord.Interaction, nimet: str):
    lista = nimet.lower().split()
    for n in lista:
        await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Lisätty {len(lista)} kanavaa.")

@bot.tree.command(name="kick_lisaa", description="Lisää yksi Kick-kanava seurantaan")
@app_commands.checks.has_permissions(administrator=True)
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    await bot.kick_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Kick lisätty: {nimi}")

@bot.tree.command(name="twitch_lista", description="Näytä seuratut Twitch-kanavat")
async def twitch_lista(interaction: discord.Interaction):
    docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(None)
    txt = "\n".join([f"• {d['nimi']}" for d in docs])
    await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description=txt if txt else "Tyhjä", color=0x9146FF))

@bot.tree.command(name="kick_lista", description="Näytä seuratut Kick-kanavat")
async def kick_lista(interaction: discord.Interaction):
    docs = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(None)
    txt = "\n".join([f"• {d['nimi']}" for d in docs])
    await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-lista", description=txt if txt else "Tyhjä", color=0x53fc18))

@bot.tree.command(name="poista", description="Poista kanava seurannasta (Twitch/Kick)")
@app_commands.checks.has_permissions(administrator=True)
async def poista(interaction: discord.Interaction, nimi: str):
    await bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()})
    await bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()})
    await interaction.response.send_message(f"🗑️ Poistettu: {nimi}")

@bot.tree.command(name="nollaa", description="Tyhjennä kaikki tämän palvelimen seuratut kanavat")
@app_commands.checks.has_permissions(administrator=True)
async def nollaa(interaction: discord.Interaction):
    await bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
    await bot.kick_col.delete_many({"guild_id": interaction.guild.id})
    await interaction.response.send_message("⚠️ Kaikki kanavat nollattu tältä palvelimelta.")

# --- KÄYNNISTYS ---
if not DISCORD_TOKEN:
    logger.error("❌ DISCORD_TOKEN PUUTTUU")
else:
    bot.run(DISCORD_TOKEN)
