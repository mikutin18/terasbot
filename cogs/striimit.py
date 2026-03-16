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
        # KORJATTU: Oikea mallipolku 404-virheen estämiseksi
        self.model_name = "models/gemini-1.5-flash"
        
        # Twitch API asetukset
        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None
        
        # Muisti live-tilassa oleville striimeille (estää tuplailmoitukset)
        # Avain: guild_id:user_login, Arvo: stream_id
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
        """Hakee uuden Twitch Access Tokenin."""
        url = f"https://id.twitch.tv/oauth2/token?client_id={self.client_id}&client_secret={self.client_secret}&grant_type=client_credentials"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url) as resp:
                    data = await resp.json()
                    self.access_token = data.get("access_token")
                    print("🔑 Twitch Access Token päivitetty.")
        except Exception as e:
            print(f"❌ Virhe Twitch-tokenin haussa: {e}")

    async def generoi_hype(self, nimi, peli, otsikko):
        """Luo innostavan ilmoitustekstin Geminillä."""
        if not self.client:
            return f"🔔 **{nimi}** on nyt livenä!"

        prompt = (
            f"Kirjoita lyhyt, innostava ja hauska Discord-ilmoitus (max 2 lausetta) "
            f"striimaajalle {nimi}, joka pelaa peliä {peli}. Striimin otsikko on: '{otsikko}'. "
            f"Käytä huumoria ja emojeita. Vastaa vain ilmoitustekstillä suomeksi."
        )

        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            print(f"❌ Gemini-hype virhe ({self.model_name}): {e}")
            return f"🔔 **{nimi}** on nyt livenä! Peli: **{peli}**"

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        """Tarkistaa striimit ja lähettää ilmoitukset."""
        await self.bot.wait_until_ready()
        
        if not self.access_token:
            await self.get_access_token()

        if not hasattr(self.bot, 'config_col'): return

        # Haetaan kaikki palvelimet, joilla on Twitch-asetukset määritetty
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
                url = f"https://api.twitch.tv/helix/streams?user_login={user}"
                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(url, headers=headers) as resp:
                            if resp.status == 200:
                                data = await resp.json()
                                streams = data.get("data", [])
                                
                                notification_key = f"{guild_id}:{user.lower()}"

                                if streams:
                                    s = streams[0]
                                    stream_id = s['id']

                                    # Estetään tuplailmoitukset: Lähetetään vain jos stream_id on muuttunut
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
                                        
                                        # Thumbnail-päivitys aikaleimalla (estää välimuistia näyttämästä vanhaa kuvaa)
                                        thumb = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                        embed.set_image(url=f"{thumb}?t={int(datetime.datetime.now().timestamp())}")
                                        
                                        await target_channel.send(embed=embed)
                                        self.sent_notifications[notification_key] = stream_id
                                else:
                                    # Jos striimi ei ole enää päällä, poistetaan muistista
                                    if notification_key in self.sent_notifications:
                                        del self.sent_notifications[notification_key]
                            
                            elif resp.status == 401: # Token vanhentunut
                                await self.get_access_token()
                                
                except Exception as e:
                    print(f"❌ Virhe tarkistettaessa käyttäjää {user}: {e}")

    @app_commands.command(name="aseta_striimit", description="📍 Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_twitch_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimi-ilmoitukset ohjattu kanavalle: {kanava.mention}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Striimit(bot))
