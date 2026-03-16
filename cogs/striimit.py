import discord
from discord.ext import commands, tasks
import aiohttp
import os
import asyncio
from google import genai

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = getattr(bot, 'ai', None)
        # KORJATTU: Lisätty models/ etuliite
        self.model_name = "models/gemini-1.5-flash"
        
        # Twitch API asetukset
        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None
        
        if not self.client:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                try:
                    self.client = genai.Client(api_key=api_key)
                except Exception as e:
                    print(f"❌ Striimit: AI-alustusvirhe: {e}")

        self.twitch_loop.start()

    def cog_unload(self):
        self.twitch_loop.cancel()

    async def get_access_token(self):
        """Hakee uuden Twitch Access Tokenin."""
        url = f"https://id.twitch.tv/oauth2/token?client_id={self.client_id}&client_secret={self.client_secret}&grant_type=client_credentials"
        async with aiohttp.ClientSession() as session:
            async with session.post(url) as resp:
                data = await resp.json()
                self.access_token = data.get("access_token")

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
            # KORJATTU: Uusi SDK:n mukainen kutsu ja virheen hallinta
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            print(f"❌ Gemini-hype virhe ({self.model_name}): {e}")
            return f"🔔 **{nimi}** hyppäsi juuri linjoille pelaamaan peliä **{peli}**!"

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        """Tarkistaa striimit ja lähettää ilmoitukset."""
        await self.bot.wait_until_ready()
        
        if not self.access_token:
            await self.get_access_token()

        if not hasattr(self.bot, 'config_col'): return

        # Haetaan kaikki palvelimet, joilla on Twitch-seuranta päällä
        cursor = self.bot.config_col.find({"twitch_users": {"$exists": True}, "twitch_channel": {"$exists": True}})
        
        async for config in cursor:
            channel_id = config.get("twitch_channel")
            target_channel = self.bot.get_channel(int(channel_id))
            if not target_channel: continue

            headers = {
                "Client-ID": self.client_id,
                "Authorization": f"Bearer {self.access_token}"
            }

            for user in config.get("twitch_users", []):
                url = f"https://api.twitch.tv/helix/streams?user_login={user}"
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=headers) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            streams = data.get("data", [])
                            
                            # Tähän väliin tulisi logiikka, jolla vältetään tuplailmoitukset 
                            # (esim. vertaamalla stream_id:tä tietokantaan)
                            if streams:
                                s = streams[0]
                                hype = await self.generoi_hype(s['user_name'], s['game_name'], s['title'])
                                
                                embed = discord.Embed(
                                    title=hype,
                                    url=f"https://twitch.tv/{user}",
                                    color=0x6441a5,
                                    timestamp=discord.utils.utcnow()
                                )
                                embed.add_field(name="Peli", value=s['game_name'], inline=True)
                                embed.add_field(name="Katsojat", value=str(s['viewer_count']), inline=True)
                                
                                # Thumbnail-päivitys
                                thumb = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                embed.set_image(url=f"{thumb}?t={int(datetime.datetime.now().timestamp())}")
                                
                                await target_channel.send(embed=embed)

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
