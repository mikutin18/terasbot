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
        
        # Twitch API asetukset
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
                    print(f"❌ Striimit: AI-alustusvirhe: {e}")

        self.twitch_loop.start()

    def cog_unload(self):
        self.twitch_loop.cancel()

    async def get_access_token(self):
        """Hakee uuden Twitch Access Tokenin turvallisesti ilman URL-virheitä."""
        auth_url = "https://id.twitch.tv/oauth2/token"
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
                        print("🔑 Twitch Access Token päivitetty onnistuneesti.")
                    else:
                        text = await resp.text()
                        print(f"❌ Twitch-auth virhe: {resp.status} - {text}")
        except Exception as e:
            print(f"❌ Kriittinen virhe Twitch-tokenin haussa: {e}")

    async def generoi_hype(self, nimi, peli, otsikko):
        """Luo innostavan ilmoitustekstin Geminillä."""
        if not self.client:
            return f"🔔 **{nimi}** on nyt livenä!"

        prompt = (
            f"Kirjoita lyhyt, innostava Discord-ilmoitus (max 2 lausetta) "
            f"striimaajalle {nimi}, joka pelaa peliä {peli}. Otsikko: '{otsikko}'. "
            f"Käytä emojeita ja vastaa vain suomeksi ilmoitustekstillä."
        )

        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            print(f"❌ Gemini-hype virhe: {e}")
            return f"🔔 **{nimi}** hyppäsi juuri linjoille pelaamaan peliä **{peli}**!"

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        """Tarkistaa striimit ja lähettää ilmoitukset."""
        await self.bot.wait_until_ready()
        
        if not self.access_token:
            await self.get_access_token()

        if not self.access_token or not hasattr(self.bot, 'config_col'):
            return

        # Haetaan palvelimet, joilla on asetukset kunnossa
        cursor = self.bot.config_col.find({
            "twitch_users": {"$exists": True, "$not": {"$size": 0}}, 
            "twitch_channel": {"$exists": True}
        })
        
        async for config in cursor:
            guild_id = config.get("guild_id")
            channel_id = config.get("twitch_channel")
            target_channel = self.bot.get_channel(int(channel_id))
            
            if not target_channel:
                continue

            headers = {
                "Client-ID": self.client_id,
                "Authorization": f"Bearer {self.access_token}"
            }

            for user in config.get("twitch_users", []):
                stream_url = f"https://api.twitch.tv/helix/streams?user_login={user}"
                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(stream_url, headers=headers) as resp:
                            if resp.status == 200:
                                data = await resp.json()
                                streams = data.get("data", [])
                                notification_key = f"{guild_id}:{user.lower()}"

                                if streams:
                                    s = streams[0]
                                    stream_id = s['id']

                                    # Lähetetään vain jos striimi on uusi
                                    if self.sent_notifications.get(notification_key) != stream_id:
                                        hype = await self.generoi_hype(s['user_name'], s['game_name'], s['title'])
                                        
                                        embed = discord.Embed(
                                            title=hype,
                                            url=f"https://twitch.tv/{user}",
                                            color=0x6441a5,
                                            timestamp=discord.utils.utcnow()
                                        )
                                        embed.add_field(name="Peli", value=s['game_name'] or "Ei määritetty", inline=True)
                                        embed.add_field(name="Katsojat", value=str(s['viewer_count']), inline=True)
                                        
                                        thumb = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                        embed.set_image(url=f"{thumb}?t={int(datetime.datetime.now().timestamp())}")
                                        
                                        await target_channel.send(embed=embed)
                                        self.sent_notifications[notification_key] = stream_id
                                else:
                                    # Poistetaan muistista kun striimi loppuu
                                    self.sent_notifications.pop(notification_key, None)
                            
                            elif resp.status == 401:
                                self.access_token = None # Pakottaa uuden tokenin ensi kerralla
                except Exception as e:
                    print(f"❌ Virhe käyttäjän {user} tarkistuksessa: {e}")

    # --- KOMENNOT ---

    twitch_group = app_commands.Group(name="twitch", description="Twitch-seurannan hallinta")

    @twitch_group.command(name="aseta_kanava", description="📍 Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_twitch_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimi-ilmoitukset ohjattu kanavalle: {kanava.mention}", ephemeral=True)

    @twitch_group.command(name="lisää", description="➕ Lisää striimaaja seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_twitch_user(self, interaction: discord.Interaction, käyttäjä: str):
        käyttäjä = käyttäjä.lower().strip()
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"twitch_users": käyttäjä}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty seurantaan: **{käyttäjä}**", ephemeral=True)

    @twitch_group.command(name="poista", description="➖ Poista striimaaja seurannasta")
    @app_commands.checks.has_permissions(administrator=True)
    async def remove_twitch_user(self, interaction: discord.Interaction, käyttäjä: str):
        käyttäjä = käyttäjä.lower().strip()
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$pull": {"twitch_users": käyttäjä}}
        )
        await interaction.response.send_message(f"❌ Poistettu seurannasta: **{käyttäjä}**", ephemeral=True)

    @twitch_group.command(name="lista", description="📜 Näytä kaikki seurattavat striimaajat")
    async def list_twitch_users(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        users = config.get("twitch_users", []) if config else []
        
        if not users:
            return await interaction.response.send_message("Ei seurattavia striimaajia.", ephemeral=True)
        
        lista = "\n".join([f"• {u}" for u in users])
        await interaction.response.send_message(f"📺 **Seurattavat striimaajat:**\n{lista}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Striimit(bot))
