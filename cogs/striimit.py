import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
import asyncio
import datetime
from google import genai

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = getattr(bot, 'ai', None)
        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None
        self.sent_notifications = {}

        if not self.client:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                try:
                    self.client = genai.Client(api_key=api_key)
                    print("✅ Striimit: AI-Client alustettu.")
                except Exception as e:
                    print(f"❌ Striimit: AI-alustusvirhe: {e}")

        self.twitch_loop.start()

    def cog_unload(self):
        self.twitch_loop.cancel()

    async def get_access_token(self):
        auth_url = "[https://id.twitch.tv/oauth2/token](https://id.twitch.tv/oauth2/token)"
        params = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "client_credentials"
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(auth_url, params=params) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        self.access_token = data.get("access_token")
                        print("🔑 Twitch Access Token päivitetty.")
                    else:
                        print(f"❌ Twitch-auth virhe: {resp.status}")
        except Exception as e:
            print(f"❌ Virhe tokenin haussa: {e}")

    async def generoi_hype(self, nimi, peli, otsikko):
        if not self.client: return f"🔔 **{nimi}** on nyt livenä!"
        prompt = f"Kirjoita lyhyt, innostava Discord-ilmoitus: {nimi} pelaa {peli}. Otsikko: '{otsikko}'. Vastaa suomeksi."
        
        # Kokeillaan eri mallinimiä jos tulee 404
        mallit = ["gemini-1.5-flash", "models/gemini-1.5-flash", "gemini-1.5-flash-latest"]
        
        for malli in mallit:
            try:
                response = await asyncio.to_thread(self.client.models.generate_content, model=malli, contents=prompt)
                return response.text.strip()
            except Exception as e:
                if "404" in str(e): continue
                print(f"❌ Gemini-hype virhe: {e}")
        
        return f"🔔 **{nimi}** on nyt livenä! Pelaamassa: **{peli}**"

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        await self.bot.wait_until_ready()
        if not self.access_token: await self.get_access_token()
        if not self.access_token or not hasattr(self.bot, 'config_col'): return

        cursor = self.bot.config_col.find({"twitch_users": {"$exists": True, "$not": {"$size": 0}}, "twitch_channel": {"$exists": True}})
        
        async for config in cursor:
            guild_id = config.get("guild_id")
            target_channel = self.bot.get_channel(int(config["twitch_channel"]))
            if not target_channel: continue

            headers = {"Client-ID": self.client_id, "Authorization": f"Bearer {self.access_token}"}

            for user in config.get("twitch_users", []):
                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(f"[https://api.twitch.tv/helix/streams?user_login=](https://api.twitch.tv/helix/streams?user_login=){user}", headers=headers) as resp:
                            if resp.status == 200:
                                data = await resp.json()
                                streams = data.get("data", [])
                                key = f"{guild_id}:{user.lower()}"
                                if streams:
                                    s = streams[0]
                                    if self.sent_notifications.get(key) != s['id']:
                                        hype = await self.generoi_hype(s['user_name'], s['game_name'], s['title'])
                                        embed = discord.Embed(title=hype, url=f"[https://twitch.tv/](https://twitch.tv/){user}", color=0x6441a5, timestamp=discord.utils.utcnow())
                                        embed.add_field(name="Peli", value=s['game_name'] or "Ei määritetty", inline=True)
                                        thumb = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                        embed.set_image(url=f"{thumb}?t={int(datetime.datetime.now().timestamp())}")
                                        await target_channel.send(embed=embed)
                                        self.sent_notifications[key] = s['id']
                                else:
                                    self.sent_notifications.pop(key, None)
                            elif resp.status == 401:
                                self.access_token = None
                except Exception as e:
                    print(f"❌ Virhe käyttäjän {user} tarkistuksessa: {e}")

    twitch_group = app_commands.Group(name="twitch", description="Twitch-seurannan hallinta")

    @twitch_group.command(name="aseta_kanava", description="📍 Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_twitch_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

    @twitch_group.command(name="lisää", description="➕ Lisää striimaaja seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_twitch_user(self, interaction: discord.Interaction, käyttäjä: str):
        käyttäjä = käyttäjä.lower().strip()
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$addToSet": {"twitch_users": käyttäjä}}, upsert=True)
        await interaction.response.send_message(f"✅ Lisätty: **{käyttäjä}**", ephemeral=True)

    @twitch_group.command(name="poista", description="➖ Poista striimaaja")
    @app_commands.checks.has_permissions(administrator=True)
    async def remove_twitch_user(self, interaction: discord.Interaction, käyttäjä: str):
        käyttäjä = käyttäjä.lower().strip()
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$pull": {"twitch_users": käyttäjä}})
        await interaction.response.send_message(f"❌ Poistettu: **{käyttäjä}**", ephemeral=True)

    @twitch_group.command(name="lista", description="📜 Näytä lista")
    async def list_twitch_users(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        users = config.get("twitch_users", []) if config else []
        if not users: return await interaction.response.send_message("Ei seurattavia.", ephemeral=True)
        await interaction.response.send_message(f"📺 **Seurattavat:**\n" + "\n".join([f"• {u}" for u in users]), ephemeral=True)

async def setup(bot):
    await bot.add_cog(Striimit(bot))
