import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
from google import genai

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_streams = {}
        # Alustetaan AI-client ilmoituksia varten
        self.ai_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        self.check_loop.start()

    def cog_unload(self):
        self.check_loop.cancel()

    # --- APUFUNKTIOT ---
    async def send_error_to_owner(self, error_msg):
        """Lähettää virheilmoituksen botin omistajalle DM:nä."""
        owner_id = os.getenv("OWNER_ID")
        if owner_id:
            try:
                owner = await self.bot.fetch_user(int(owner_id))
                await owner.send(f"⚠️ **TeräsBot Striimi-virhe:**\n```{error_msg}```")
            except Exception as e:
                print(f"❌ Ei voitu lähettää DM:ää omistajalle: {e}")

    async def get_twitch_token(self):
        try:
            c_id = os.getenv("TWITCH_CLIENT_ID")
            c_sec = os.getenv("TWITCH_CLIENT_SECRET")
            url = f"https://id.twitch.tv/oauth2/token?client_id={c_id}&client_secret={c_sec}&grant_type=client_credentials"
            async with aiohttp.ClientSession() as s:
                async with s.post(url) as r:
                    if r.status == 200:
                        data = await r.json()
                        return data.get("access_token")
                    else:
                        await self.send_error_to_owner(f"Twitch Token virhe: Status {r.status}")
                        return None
        except Exception as e:
            await self.send_error_to_owner(f"Twitch Token poikkeus: {e}")
            return None

    async def get_announce_channel(self, g_id):
        conf = await self.bot.config_col.find_one({"guild_id": g_id})
        if not conf: return None
        
        ch_id = conf.get("striimi_ilmoitus_kanava")
        if ch_id:
            try:
                channel = self.bot.get_channel(int(ch_id))
                if not channel:
                    channel = await self.bot.fetch_channel(int(ch_id))
                return channel
            except:
                return None
        return None

    # --- AUTOMAATIO ---
    @commands.Cog.listener()
    async def on_ready(self):
        print("🔍 Tarkistetaan striimaajat käynnistyksessä...")
        for guild in self.bot.guilds:
            for member in guild.members:
                await self.check_and_add_streaming_member(member)

    @commands.Cog.listener()
    async def on_presence_update(self, before, after):
        await self.check_and_add_streaming_member(after)

    async def check_and_add_streaming_member(self, member):
        if member.bot or not member.guild: return
        if not any(r.name == "Striimaaja" for r in member.roles): return

        for activity in member.activities:
            if isinstance(activity, discord.Streaming):
                if activity.platform and activity.platform.lower() == "twitch":
                    twitch_nimi = activity.url.split("/")[-1].lower()
                    await self.bot.db["twitch_follows"].update_one(
                        {"guild_id": member.guild.id, "twitch_name": twitch_nimi},
                        {"$set": {"twitch_name": twitch_nimi}},
                        upsert=True
                    )

    # --- PÄÄSILMUKKA (1 minuutin välein) ---
    @tasks.loop(minutes=1)
    async def check_loop(self):
        try:
            twitch_token = await self.get_twitch_token()
            if twitch_token:
                headers = {"Client-ID": os.getenv("TWITCH_CLIENT_ID"), "Authorization": f"Bearer {twitch_token}"}
                cursor = self.bot.db["twitch_follows"].find({})
                async with aiohttp.ClientSession() as s:
                    async for entry in cursor:
                        name, g_id = entry["twitch_name"], entry["guild_id"]
                        async with s.get(f"https://api.twitch.tv/helix/streams?user_login={name}", headers=headers) as r:
                            if r.status == 200:
                                data = await r.json()
                                live_data = data.get("data", [])
                                is_live = len(live_data) > 0
                                key = f"twitch_{g_id}_{name}"
                                
                                if is_live and self.active_streams.get(key) != "live":
                                    self.active_streams[key] = "live"
                                    await self.announce_live(g_id, live_data[0], "twitch")
                                elif not is_live:
                                    self.active_streams[key] = "offline"
                            elif r.status == 401:
                                await self.send_error_to_owner("Twitch API 401: Token vanhentunut.")

            # KICK TARKISTUS
            kick_cursor = self.bot.db["kick_follows"].find({})
            async with aiohttp.ClientSession() as s:
                async for entry in kick_cursor:
                    name, g_id = entry["kick_name"], entry["guild_id"]
                    async with s.get(f"https://kick.com/api/v1/channels/{name}", headers={"User-Agent": "Mozilla/5.0"}) as r:
                        if r.status == 200:
                            data = await r.json()
                            live_data = data.get("livestream")
                            is_live = live_data is not None
                            key = f"kick_{g_id}_{name}"
                            
                            if is_live and self.active_streams.get(key) != "live":
                                self.active_streams[key] = "live"
                                await self.announce_live(g_id, data, "kick")
                            elif not is_live:
                                self.active_streams[key] = "offline"
        except Exception as e:
            print(f"Loop virhe: {e}")
            # Emme lähetä DM:ää jokaisesta loop-virheestä spämmimisen välttämiseksi, 
            # ellet halua lisätä sitä tästä.

    # --- ILMOITUKSET ---
    async def announce_live(self, g_id, d, platform):
        ch = await self.get_announce_channel(g_id)
        if not ch: return

        user_name = d['user_name'] if platform == "twitch" else d['user']['username']
        title = d.get('title', 'Ei otsikkoa') if platform == "twitch" else d['livestream'].get('session_title', 'Ei otsikkoa')
        game = d.get('game_name', 'Tuntematon peli') if platform == "twitch" else d.get('category', {}).get('name', 'Joku peli')
        
        prompt = (
            f"Luo lyhyt (max 2 lausetta), innostava ja hieman humoristinen Discord-ilmoitus striimaajalle {user_name}. "
            f"Hän striimaa peliä {game} otsikolla '{title}'. "
            f"Käytä hymiöitä. Vain suomenkielinen ilmoitusteksti."
        )

        try:
            response = self.ai_client.models.generate_content(model="gemini-1.5-flash", contents=prompt)
            promo_teksti = response.text
        except Exception as e:
            print(f"❌ AI-virhe: {e}")
            promo_teksti = f"🔴 {user_name} hyppäsi juuri livenä! Tule mukaan!"

        color = 0x9146FF if platform == "twitch" else 0x53FC18
        url = f"https://twitch.tv/{d.get('user_login', user_name)}" if platform == "twitch" else f"https://kick.com/{d.get('slug', user_name)}"
        
        e = discord.Embed(title=f"🎬 {user_name} on livenä!", description=promo_teksti, url=url, color=color)
        e.add_field(name="Peli", value=game, inline=True)
        e.add_field(name="Striimi", value=title, inline=True)

        if platform == "twitch":
            e.set_image(url=d['thumbnail_url'].replace("{width}","1280").replace("{height}","720"))
        elif d.get('livestream') and d['livestream'].get('thumbnail'):
            e.set_image(url=d['livestream']['thumbnail']['url'])

        await ch.send(content="@everyone", embed=e)

    # --- KOMENNOT ---
    @app_commands.command(name="striimi_kanava", description="📍 Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_notify_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"striimi_ilmoitus_kanava": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ilmoitukset kanavalle: {kanava.mention}")

    twitch_group = app_commands.Group(name="twitch", description="Twitch-seuranta")

    @twitch_group.command(name="testi", description="🧪 Testaa ilmoitusjärjestelmää")
    async def twitch_test(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        fake_data = {
            'user_name': nimi, 'user_login': nimi.lower(),
            'title': 'Testistriimi - Järjestelmä toimii!',
            'game_name': 'Testaus',
            'thumbnail_url': 'https://static-cdn.jtvnw.net/ttv-static/404_preview-1280x720.jpg'
        }
        await self.announce_live(interaction.guild_id, fake_data, "twitch")
        await interaction.followup.send("✅ Testi-ilmoitus lähetetty!")

    @twitch_group.command(name="lisaa", description="Lisää Twitch-seuranta")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["twitch_follows"].update_one(
            {"guild_id": interaction.guild_id, "twitch_name": nimi.lower()},
            {"$set": {"twitch_name": nimi.lower()}}, upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty: {nimi}")

    @twitch_group.command(name="lista", description="Näytä seurattavat")
    async def twitch_list(self, interaction: discord.Interaction):
        cursor = self.bot.db["twitch_follows"].find({"guild_id": interaction.guild_id})
        nimet = [entry["twitch_name"] async for entry in cursor]
        await interaction.response.send_message(f"📜 **Seurannassa:** {', '.join(nimet) if nimet else 'Tyhjää.'}")

    @twitch_group.command(name="poista", description="Poista seuranta")
    async def twitch_remove(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["twitch_follows"].delete_one({"guild_id": interaction.guild_id, "twitch_name": nimi.lower()})
        await interaction.response.send_message(f"🗑️ Poistettu: {nimi}")

async def setup(bot):
    await bot.add_cog(Striimit(bot))
