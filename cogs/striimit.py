import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
import google.generativeai as palautus_ai # Käytetään vakaata kirjastoa

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_streams = {}
        # Alustetaan vakaa AI
        palautus_ai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        self.model = palautus_ai.GenerativeModel('gemini-1.5-flash')
        self.check_loop.start()

    def cog_unload(self):
        self.check_loop.cancel()

    async def get_twitch_token(self):
        c_id = os.getenv("TWITCH_CLIENT_ID") or os.getenv("TWITCH_ID")
        c_sec = os.getenv("TWITCH_CLIENT_SECRET") or os.getenv("TWITCH_SECRET")
        if not c_id or not c_sec: return None
        url = f"https://id.twitch.tv/oauth2/token?client_id={c_id}&client_secret={c_sec}&grant_type=client_credentials"
        try:
            async with aiohttp.ClientSession() as s:
                async with s.post(url) as r:
                    if r.status == 200:
                        data = await r.json()
                        return data.get("access_token")
                    return None
        except: return None

    @tasks.loop(minutes=1)
    async def check_loop(self):
        try:
            twitch_token = await self.get_twitch_token()
            c_id = os.getenv("TWITCH_CLIENT_ID") or os.getenv("TWITCH_ID")
            if twitch_token and c_id:
                headers = {"Client-ID": c_id, "Authorization": f"Bearer {twitch_token}"}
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
                                    await self.announce_live(g_id, live_data[0])
                                elif not is_live:
                                    self.active_streams[key] = "offline"
        except Exception as e:
            print(f"Striimi-loop virhe: {e}")

    async def announce_live(self, g_id, d):
        conf = await self.bot.config_col.find_one({"guild_id": g_id})
        ch_id = conf.get("striimi_ilmoitus_kanava") if conf else None
        if not ch_id: return
        try:
            channel = self.bot.get_channel(int(ch_id)) or await self.bot.fetch_channel(int(ch_id))
        except: return
        
        user_name = d['user_name']
        promo_teksti = f"🔴 {user_name} on nyt livenä! Tule mukaan katsomaan!"
        
        try:
            # Käytetään vakaata kirjastoa generointiin
            prompt = f"Luo lyhyt ja innostava suomenkielinen ilmoitus striimaajalle {user_name}. Käytä hymiöitä."
            response = self.model.generate_content(prompt)
            if response.text:
                promo_teksti = response.text
        except Exception as e:
            print(f"❌ AI-virhe (vakaa kirjasto): {e}")

        e = discord.Embed(title=f"🎬 {user_name} on livenä!", description=promo_teksti, url=f"https://twitch.tv/{d['user_login']}", color=0x9146FF)
        e.add_field(name="Peli", value=d.get('game_name', 'Tuntematon'), inline=True)
        e.set_image(url=d['thumbnail_url'].replace("{width}","1280").replace("{height}","720"))
        await channel.send(content="@everyone", embed=e)

    @app_commands.command(name="striimi_testi", description="🧪 Testaa ilmoitusta")
    async def twitch_test(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        fake_data = {'user_name': nimi, 'user_login': nimi.lower(), 'game_name': 'Testaus', 'thumbnail_url': 'https://static-cdn.jtvnw.net/ttv-static/404_preview-1280x720.jpg'}
        await self.announce_live(interaction.guild_id, fake_data)
        await interaction.followup.send("✅ Testattu!")

async def setup(bot):
    await bot.add_cog(Striimit(bot))
