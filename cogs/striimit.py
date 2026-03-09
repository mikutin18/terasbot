import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
from google import genai # Uusi standardi AI-kutsuille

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
    async def get_twitch_token(self):
        c_id = os.getenv("TWITCH_CLIENT_ID")
        c_sec = os.getenv("TWITCH_CLIENT_SECRET")
        url = f"https://id.twitch.tv/oauth2/token?client_id={c_id}&client_secret={c_sec}&grant_type=client_credentials"
        async with aiohttp.ClientSession() as s:
            async with s.post(url) as r:
                data = await r.json()
                return data.get("access_token")

    async def get_announce_channel(self, g_id):
        conf = await self.bot.config_col.find_one({"guild_id": g_id})
        ch_id = conf.get("twitch_announce_channel") if conf else None
        if ch_id:
            try:
                return self.bot.get_channel(int(ch_id))
            except:
                return None
        return None

    # --- AUTOMAATTINEN TUNNISTUS (Presence) ---
    @commands.Cog.listener()
    async def on_presence_update(self, before, after):
        if not after.guild or after.bot:
            return

        on_striimaaja = any(r.name == "Striimaaja" for r in after.roles)
        if not on_striimaaja:
            return

        for activity in after.activities:
            if isinstance(activity, discord.Streaming):
                if activity.platform and activity.platform.lower() == "twitch":
                    twitch_nimi = activity.url.split("/")[-1].lower()
                    
                    await self.bot.db["twitch_follows"].update_one(
                        {"guild_id": after.guild.id, "twitch_name": twitch_nimi},
                        {"$set": {"twitch_name": twitch_nimi}},
                        upsert=True
                    )

    # --- PÄÄSILMUKKA ---
    @tasks.loop(minutes=2)
    async def check_loop(self):
        # 1. TWITCH TARKISTUS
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

        # 2. KICK TARKISTUS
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

    # --- ILMOITUKSET (AI-HIGHLIGHT) ---
    async def announce_live(self, g_id, d, platform):
        ch = await self.get_announce_channel(g_id)
        if not ch: return

        # Haetaan perustiedot AI-prompteja varten
        user_name = d['user_name'] if platform == "twitch" else d['user']['username']
        title = d.get('title', 'Ei otsikkoa') if platform == "twitch" else d['livestream'].get('session_title', 'Ei otsikkoa')
        game = d.get('game_name', 'Tuntematon peli') if platform == "twitch" else d.get('category', {}).get('name', 'Joku peli')
        
        # Luodaan uniikki myyntipuhe Geminillä
        prompt = (
            f"Luo lyhyt (max 2 lausetta), innostava ja hieman humoristinen Discord-ilmoitus striimaajalle {user_name}. "
            f"Hän striimaa peliä {game} otsikolla '{title}'. "
            f"Käytä hymiöitä. Vain suomenkielinen ilmoitusteksti."
        )

        try:
            response = self.ai_client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt
            )
            promo_teksti = response.text
        except Exception as e:
            promo_teksti = f"🔴 {user_name} on nyt livenä! Tule katsomaan menoa."
            print(f"AI Highlight virhe: {e}")

        # Rakennetaan Embed
        color = 0x9146FF if platform == "twitch" else 0x53FC18
        url = f"https://twitch.tv/{d.get('user_login', user_name)}" if platform == "twitch" else f"https://kick.com/{d.get('slug', user_name)}"
        
        e = discord.Embed(title=f"🎬 {user_name} hyppäsi livenä!", description=promo_teksti, url=url, color=color)
        e.add_field(name="Peli", value=game, inline=True)
        e.add_field(name="Otsikko", value=title, inline=True)

        if platform == "twitch":
            e.set_image(url=d['thumbnail_url'].replace("{width}","1280").replace("{height}","720"))
        elif d.get('livestream') and d['livestream'].get('thumbnail'):
            e.set_image(url=d['livestream']['thumbnail']['url'])

        await ch.send(content="@everyone", embed=e)

    # --- ASETUKSET JA HALLINTA ---
    @app_commands.command(name="striimi_kanava", description="📍 Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_notify_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"twitch_announce_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ilmoitukset ohjattu kanavalle: {kanava.mention}")

    # TWITCH RYHMÄ
    twitch_group = app_commands.Group(name="twitch", description="Twitch-seurannan hallinta")

    @twitch_group.command(name="lisaa", description="Lisää Twitch-striimaaja seurantaan")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["twitch_follows"].update_one(
            {"guild_id": interaction.guild_id, "twitch_name": nimi.lower()},
            {"$set": {"twitch_name": nimi.lower()}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Twitch-seuranta lisätty: {nimi}")

    @twitch_group.command(name="poista", description="Poista Twitch-striimaaja seurannasta")
    async def twitch_remove(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["twitch_follows"].delete_one({"guild_id": interaction.guild_id, "twitch_name": nimi.lower()})
        await interaction.response.send_message(f"🗑️ Poistettu Twitch-seurannasta: {nimi}")

    @twitch_group.command(name="lista", description="Näytä seurattavat Twitch-kanavat")
    async def twitch_list(self, interaction: discord.Interaction):
        cursor = self.bot.db["twitch_follows"].find({"guild_id": interaction.guild_id})
        nimet = [entry["twitch_name"] async for entry in cursor]
        await interaction.response.send_message(f"📜 **Seurattavat Twitch-kanavat:**\n{', '.join(nimet) if nimet else 'Ei seurattavia kanavia.'}")

    @twitch_group.command(name="nollaa", description="🗑️ Tyhjennä KAIKKI seurattavat Twitch-kanavat")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_clear(self, interaction: discord.Interaction):
        await self.bot.db["twitch_follows"].delete_many({"guild_id": interaction.guild_id})
        await interaction.response.send_message("💥 Kaikki Twitch-kanavat poistettu seurannasta.")

    # KICK RYHMÄ
    kick_group = app_commands.Group(name="kick", description="Kick-seurannan hallinta")

    @kick_group.command(name="lisaa", description="Lisää Kick-striimaaja seurantaan")
    async def kick_add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["kick_follows"].update_one(
            {"guild_id": interaction.guild_id, "kick_name": nimi.lower()},
            {"$set": {"kick_name": nimi.lower()}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Kick-seuranta lisätty: {nimi}")

    @kick_group.command(name="poista", description="Poista Kick-striimaaja seurannasta")
    async def kick_remove(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["kick_follows"].delete_one({"guild_id": interaction.guild_id, "kick_name": nimi.lower()})
        await interaction.response.send_message(f"🗑️ Poistettu Kick-seurannasta: {nimi}")

    @kick_group.command(name="lista", description="Näytä seurattavat Kick-kanavat")
    async def kick_list(self, interaction: discord.Interaction):
        cursor = self.bot.db["kick_follows"].find({"guild_id": interaction.guild_id})
        nimet = [entry["kick_name"] async for entry in cursor]
        await interaction.response.send_message(f"📜 **Seurattavat Kick-kanavat:**\n{', '.join(nimet) if nimet else 'Ei seurattavia kanavia.'}")

async def setup(bot):
    await bot.add_cog(Striimit(bot))
