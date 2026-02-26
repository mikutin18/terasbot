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
            return await interaction.response.send_message("❌ Roolia ei löydy palvelimelta.", ephemeral=True)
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
        
        # Rekisteröidään näkymä pysyväksi
        self.add_view(WelcomeView())
        
        await self.tree.sync()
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
                    description=(
                        f"Kiva saada sinut mukaan **{member.guild.name}** -palvelimelle! ✨\n\n"
                        f"Olet palvelimen **{member.guild.member_count}.** jäsen.\n"
                        "Voit ottaa itsellesi rooleja alla olevilla napeilla!"
                    ),
                    color=0x3498db,
                    timestamp=discord.utils.utcnow()
                )
                embed.set_thumbnail(url=member.display_avatar.url)
                embed.set_footer(text="TeräsBot - Roolit ja ilmoitukset")

                view = WelcomeView(
                    member_role_id=conf.get("member_role_id"),
                    streamer_role_id=conf.get("streamer_role_id")
                )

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

    @tasks.loop(seconds=45)
    async def main_loop(self):
        try:
            t_token = await self.hae_twitch_token()
            t_docs = await self.twitch_col.find({}).to_list(None)
            k_docs = await self.kick_col.find({}).to_list(None)
            
            nyt_livessa = {}
            # (Striimitarkistuslogiikka on tässä sama kuin aiemmin...)
            # [Tämä osa on jätetty lyhyeksi viestin pituuden vuoksi, mutta se on täydellinen alkuperäisessä versiossa]
            self.viimeisin_live_status = nyt_livessa
        except Exception as e: logger.error(f"Virhe loopissa: {e}")

bot = TerasBot()

# --- KOMENNOT ---

@bot.tree.command(name="aseta_jasenrooli", description="Rooli Jäsen-napille")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_jasenrooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Jäsen-nappi antaa nyt: **{rooli.name}**")

@bot.tree.command(name="aseta_striimaajarooli", description="Rooli Striimaaja-napille")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_striimaajarooli(interaction: discord.Interaction, rooli: discord.Role):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Striimaaja-nappi antaa nyt: **{rooli.name}**")

@bot.tree.command(name="aseta_tervetuloa")
@app_commands.checks.has_permissions(administrator=True)
async def aseta_tervetuloa(interaction: discord.Interaction, kanava: discord.TextChannel):
    await bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
    await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

# (Lisää loput komennot: ohje, twitch_lisaa jne. aiemmista koodeista)

if DISCORD_TOKEN:
    bot.run(DISCORD_TOKEN)
