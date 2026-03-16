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
        self.model_name = "gemini-1.5-flash"
        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None
        self.sent_notifications = {}

        if not self.client:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                try:
                    self.client = genai.Client(api_key=api_key, http_options={'api_version': 'v1'})
                    print("✅ Striimit: AI-Client alustettu (v1).")
                except Exception as e:
                    print(f"❌ Striimit AI-virhe: {e}")

        self.twitch_loop.start()

    def cog_unload(self):
        self.twitch_loop.cancel()

    async def get_access_token(self):
        url = f"[https://id.twitch.tv/oauth2/token?client_id=](https://id.twitch.tv/oauth2/token?client_id=){self.client_id}&client_secret={self.client_secret}&grant_type=client_credentials"
        async with aiohttp.ClientSession() as session:
            async with session.post(url) as resp:
                data = await resp.json()
                self.access_token = data.get("access_token")

    async def generoi_hype(self, nimi, peli, otsikko):
        if not self.client: return f"🔔 **{nimi}** on nyt livenä!"
        prompt = f"Kirjoita lyhyt, innostava ilmoitus: {nimi} pelaa {peli}. Otsikko: '{otsikko}'. Vastaa suomeksi."
        try:
            # KORJATTU: Suora mallinimi ilman polkuja
            response = await asyncio.to_thread(self.client.models.generate_content, model=self.model_name, contents=prompt)
            return response.text.strip()
        except Exception as e:
            print(f"❌ Gemini-virhe (striimit): {e}")
            return f"🔔 **{nimi}** on nyt livenä! Pelaamassa: **{peli}**"

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        await self.bot.wait_until_ready()
        if not self.access_token: await self.get_access_token()
        if not hasattr(self.bot, 'config_col'): return

        cursor = self.bot.config_col.find({"twitch_users": {"$exists": True}, "twitch_channel": {"$exists": True}})
        async for config in cursor:
            guild_id = config.get("guild_id")
            channel = self.bot.get_channel(int(config["twitch_channel"]))
            if not channel: continue

            headers = {"Client-ID": self.client_id, "Authorization": f"Bearer {self.access_token}"}
            for user in config.get("twitch_users", []):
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
                                    embed = discord.Embed(title=hype, url=f"[https://twitch.tv/](https://twitch.tv/){user}", color=0x6441a5)
                                    embed.add_field(name="Peli", value=s['game_name'], inline=True)
                                    thumb = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                    embed.set_image(url=f"{thumb}?t={int(datetime.datetime.now().timestamp())}")
                                    await channel.send(embed=embed)
                                    self.sent_notifications[key] = s['id']
                            else: self.sent_notifications.pop(key, None)

    twitch_group = app_commands.Group(name="twitch", description="Twitch-seurannan hallinta")

    @twitch_group.command(name="aseta_kanava", description="Aseta kanava ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    @twitch_group.command(name="lisää", description="Lisää striimaaja seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_user(self, interaction: discord.Interaction, käyttäjä: str):
        käyttäjä = käyttäjä.lower().strip()
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$addToSet": {"twitch_users": käyttäjä}}, upsert=True)
        await interaction.response.send_message(f"✅ Lisätty seurantaan: **{käyttäjä}**")

    @twitch_group.command(name="poista", description="Poista striimaaja seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def remove_user(self, interaction: discord.Interaction, käyttäjä: str):
        käyttäjä = käyttäjä.lower().strip()
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$pull": {"twitch_users": käyttäjä}})
        await interaction.response.send_message(f"❌ Poistettu seurannasta: **{käyttäjä}**")

    @twitch_group.command(name="lista", description="Näytä kaikki seurattavat striimaajat")
    async def list_users(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        users = config.get("twitch_users", []) if config else []
        if not users: return await interaction.response.send_message("Ei seurattavia striimaajia.")
        await interaction.response.send_message("📺 **Seurattavat:**\n" + "\n".join([f"- {u}" for u in users]))

async def setup(bot):
    await bot.add_cog(Striimit(bot))
