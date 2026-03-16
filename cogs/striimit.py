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
                except Exception as e:
                    print(f"❌ Gemini alustusvirhe: {e}")

        self.twitch_loop.start()

    def cog_unload(self):
        self.twitch_loop.cancel()

    async def get_access_token(self):
        """Hakee Twitch Access Tokenin."""
        url = "https://id.twitch.tv/oauth2/token"
        data = {
            "client_id": str(self.client_id).strip(),
            "client_secret": str(self.client_secret).strip(),
            "grant_type": "client_credentials"
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, data=data) as resp:
                    if resp.status == 200:
                        res_json = await resp.json()
                        self.access_token = res_json.get("access_token")
                        print("🔑 Twitch Access Token päivitetty onnistuneesti.")
                    else:
                        print(f"❌ Twitch-auth virhe: {resp.status}")
        except Exception as e:
            print(f"❌ Virhe tokenin haussa: {e}")

    async def generoi_hype(self, nimi, peli, otsikko):
        """Luo hype-tekstin kokeillen eri mallinimiä."""
        if not self.client:
            return f"🔔 **{nimi}** on nyt livenä!"

        prompt = (
            f"Kirjoita yksi innostava ja lyhyt Discord-ilmoitus suomeksi. "
            f"Striimaaja {nimi} pelaa peliä {peli}. Otsikko: '{otsikko}'. "
            f"Käytä emojeita ja vastaa vain yhdellä lauseella."
        )
        
        for model_name in ["gemini-1.5-flash", "models/gemini-1.5-flash"]:
            try:
                response = await asyncio.to_thread(
                    self.client.models.generate_content,
                    model=model_name,
                    contents=prompt
                )
                if response and response.text:
                    return response.text.strip()
            except Exception:
                continue
        
        return f"🔥 **{nimi}** on livenä! Pelaamassa: **{peli}**. Tule mukaan! 🚀"

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        await self.bot.wait_until_ready()
        if not self.access_token:
            await self.get_access_token()
        if not self.access_token or not hasattr(self.bot, 'config_col'):
            return

        cursor = self.bot.config_col.find({
            "twitch_users": {"$exists": True, "$not": {"$size": 0}}, 
            "twitch_channel": {"$exists": True}
        })
        
        async for config in cursor:
            guild_id = config.get("guild_id")
            channel = self.bot.get_channel(int(config["twitch_channel"]))
            if not channel: continue

            headers = {
                "Client-ID": self.client_id,
                "Authorization": f"Bearer {self.access_token}"
            }

            for user in config.get("twitch_users", []):
                api_url = f"https://api.twitch.tv/helix/streams?user_login={user}"
                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(api_url, headers=headers) as resp:
                            if resp.status == 200:
                                d = await resp.json()
                                streams = d.get("data", [])
                                key = f"{guild_id}:{user.lower()}"
                                
                                if streams:
                                    s = streams[0]
                                    if self.sent_notifications.get(key) != s['id']:
                                        hype = await self.generoi_hype(s['user_name'], s['game_name'], s['title'])
                                        embed = discord.Embed(
                                            title=hype, 
                                            url=f"https://twitch.tv/{user}", 
                                            color=0x6441a5,
                                            timestamp=discord.utils.utcnow()
                                        )
                                        embed.add_field(name="Peli", value=s['game_name'] or "Muu", inline=True)
                                        embed.add_field(name="Katsojat", value=str(s['viewer_count']), inline=True)
                                        t_url = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                        embed.set_image(url=f"{t_url}?t={int(datetime.datetime.now().timestamp())}")
                                        await channel.send(embed=embed)
                                        self.sent_notifications[key] = s['id']
                                else:
                                    self.sent_notifications.pop(key, None)
                            elif resp.status == 401:
                                self.access_token = None
                except Exception as e:
                    print(f"❌ Virhe seurannassa ({user}): {e}")

    # --- KOMENNOT PALAUTETTU MUOTOON /TWITCH ---
    tw_grp = app_commands.Group(name="twitch", description="TeräsBotin Twitch-asetukset")

    @tw_grp.command(name="aseta_kanava", description="📍 Aseta ilmoituskanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    @tw_grp.command(name="lisää", description="➕ Lisää striimaaja seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_u(self, interaction: discord.Interaction, käyttäjä: str):
        u = käyttäjä.lower().strip()
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$addToSet": {"twitch_users": u}}, upsert=True)
        await interaction.response.send_message(f"✅ **{u}** lisätty seurantaan!")

    @tw_grp.command(name="poista", description="➖ Poista striimaaja")
    @app_commands.checks.has_permissions(administrator=True)
    async def rem_u(self, interaction: discord.Interaction, käyttäjä: str):
        u = käyttäjä.lower().strip()
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$pull": {"twitch_users": u}})
        await interaction.response.send_message(f"❌ **{u}** poistettu seurannasta.")

    @tw_grp.command(name="lista", description="📜 Näytä kaikki seurattavat")
    async def list_u(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        users = config.get("twitch_users", []) if config else []
        if not users:
            return await interaction.response.send_message("Ei seurattavia striimaajia.")
        await interaction.response.send_message(f"📺 **Seurannassa:**\n" + "\n".join([f"• {u}" for u in users]))

async def setup(bot):
    await bot.add_cog(Striimit(bot))
