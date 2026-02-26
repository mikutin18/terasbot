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
        await self.toggle_role(interaction, role)

    @discord.ui.button(label="Ota Striimaaja-rooli 🎥", style=discord.ButtonStyle.blurple, custom_id="role_streamer")
    async def streamer_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.streamer_role_id:
            return await interaction.response.send_message("❌ Striimaaja-roolia ei ole määritetty.", ephemeral=True)
        role = interaction.guild.get_role(self.streamer_role_id)
        await self.toggle_role(interaction, role)

    async def toggle_role(self, interaction, role):
        if not role:
            return await interaction.response.send_message("❌ Roolia ei löydy.", ephemeral=True)
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"✅ Rooli **{role.name}** poistettu.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"✅ Sinulle on annettu rooli: **{role.name}**!", ephemeral=True)

# --- BOTTI LUOKKA ---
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
        
        self.add_view(WelcomeView())
        
        # Pakotettu synkronointi korjaa "komento vanhentunut" virheet
        logger.info("Synkronoidaan Slash-komennot...")
        await self.tree.sync()
        logger.info("Synkronointi valmis!")
        
        if not self.main_loop.is_running(): self.main_loop.start()
        
        app = web.Application()
        app.add_routes([web.get('/', lambda r: web.json_response({"status": "online"}))])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', PORT).start()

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
                embed.set_thumbnail(url=member.display_avatar.url)
                view = WelcomeView(conf.get("member_role_id"), conf.get("streamer_role_id"))
                try: await chan.send(content=member.mention, embed=embed, view=view)
                except: pass

    # --- TÄHÄN TULISI TWITCH/KICK LOGIIKKA (Main Loop jne.) ---
    # (Pidetään koodi luettavana jättämällä haku-rutiinit tästä välistä)

bot = TerasBot()

# --- KOMENNOT (KUVAN MUKAISESTI) ---

@bot.tree.command(name="ohje", description="Näytä botin käyttöohjeet")
async def ohje(interaction: discord.Interaction):
    emb = discord.Embed(title="🤖 Teräsbot - Käyttöohjeet", color=0x3498db)
    emb.description = "Tässä on komennot botin käyttöön. Raja: **75 kanavaa**."
    
    emb.add_field(name="⚙️ Asetukset (Admin)", value=(
        "`/aseta_kanava` - Ilmoituskanava.\n"
        "`/aseta_rooli` - Ping-rooli.\n"
        "`/aseta_live_rooli` - Automaattinen live-rooli.\n"
        "`/aseta_tervetuloa` - Tervetulokanava."
    ), inline=False)
    
    emb.add_field(name="➕ Seurannan lisääminen", value=(
        "`/twitch_lisaa` - Yksi Twitch-kanava.\n"
        "`/twitch_massalisaa` - Useita nimiä (erota välilyönnillä).\n"
        "`/kick_lisaa` - Kick-kanava."
    ), inline=False)
    
    emb.add_field(name="📋 Hallinta", value=(
        "`/twitch_lista` | `/kick_lista` - Näytä seuratut.\n"
        "`/poista` - Lopeta seuranta.\n"
        "`/nollaa` - Tyhjennä kaikki asetukset."
    ), inline=False)
    
    await interaction.response.send_message(embed=emb)

@bot.tree.command(name="aseta_kanava")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_kanava(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Ilmoituskanava asetettu: {kanava.mention}")

@bot.tree.command(name="aseta_rooli")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"ping_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Ping-rooli asetettu: {rooli.name}")

@bot.tree.command(name="aseta_live_rooli")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_live_rooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"live_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Live-rooli asetettu: {rooli.name}")

@bot.tree.command(name="aseta_tervetuloa")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_tervetuloa(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

@bot.tree.command(name="twitch_lisaa")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_lisaa(interaction: discord.Interaction, nimi: str):
    await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Twitch lisätty: {nimi}")

@bot.tree.command(name="twitch_massalisaa")
@app_commands.checks.has_permissions(administrator=True)
async def twitch_massalisaa(interaction: discord.Interaction, nimet: str):
    lista = nimet.lower().split()
    for n in lista:
        await bot.twitch_col.update_one({"guild_id": interaction.guild.id, "nimi": n}, {"$set": {"nimi": n, "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Lisätty {len(lista)} Twitch-kanavaa.")

@bot.tree.command(name="kick_lisaa")
@app_commands.checks.has_permissions(administrator=True)
async def kick_lisaa(interaction: discord.Interaction, nimi: str):
    await bot.kick_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Kick lisätty: {nimi}")

@bot.tree.command(name="twitch_lista")
async def twitch_lista(interaction: discord.Interaction):
    docs = await bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(None)
    txt = "\n".join([f"• {d['nimi']}" for d in docs])
    await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description=txt if txt else "Tyhjä", color=0x9146FF))

@bot.tree.command(name="kick_lista")
async def kick_lista(interaction: discord.Interaction):
    docs = await bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(None)
    txt = "\n".join([f"• {d['nimi']}" for d in docs])
    await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-lista", description=txt if txt else "Tyhjä", color=0x53fc18))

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
    await interaction.response.send_message("⚠️ Kaikki seuratut kanavat poistettu.")

# --- KÄYNNISTYS ---
bot.run(DISCORD_TOKEN)
