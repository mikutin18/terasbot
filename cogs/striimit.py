import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
import asyncio
import datetime

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None
        self.sent_notifications = {} # Muisti livenä olevista: {f"{guild_id}:{user}": {"id": stream_id}}
        self.twitch_loop.start()

    def cog_unload(self):
        self.twitch_loop.cancel()

    async def get_access_token(self):
        """Hakee uuden OAuth-tokenin Twitchiltä."""
        url = "https://id.twitch.tv/oauth2/token"
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "client_credentials"
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, data=data) as resp:
                    if resp.status == 200:
                        res_json = await resp.json()
                        self.access_token = res_json.get("access_token")
                        print("🔑 Twitch: Uusi access token haettu.")
        except Exception as e:
            print(f"❌ Twitch: Virhe tokenin haussa: {e}")

    async def generoi_hype(self, nimi, peli):
        """Käyttää Geminiä luomaan innostavan ilmoitustekstin."""
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = f"Kirjoita lyhyt, innostava ja hauska Discord-ilmoitus (max 1 lause), jossa kerrotaan että {nimi} on livenä pelaamassa peliä {peli}. Käytä emojeita."
                response = self.bot.ai.models.generate_content(model="gemini-2.0-flash", contents=prompt)
                return response.text.strip()
            except:
                pass
        return f"🔥 **{nimi}** on nyt livenä! Tule mukaan katsomaan!"

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        await self.bot.wait_until_ready()
        if not self.client_id or not self.client_secret: return
        if not self.access_token: await self.get_access_token()
        if not hasattr(self.bot, 'config_col'): return

        # Haetaan kaikki palvelimet, joilla on Twitch-listoja
        cursor = self.bot.config_col.find({"twitch_users": {"$exists": True, "$not": {"$size": 0}}})
        
        async with aiohttp.ClientSession() as session:
            async for config in cursor:
                guild_id = config["guild_id"]
                channel_id = config.get("twitch_channel")
                users = config.get("twitch_users", [])
                
                if not channel_id or not users: continue
                channel = self.bot.get_channel(int(channel_id))
                if not channel: continue

                headers = {
                    "Client-ID": self.client_id, 
                    "Authorization": f"Bearer {self.access_token}"
                }
                
                # Rakennetaan haku (max 100 käyttäjää kerralla)
                query = "&user_login=".join(users)
                api_url = f"https://api.twitch.tv/helix/streams?user_login={query}"

                async with session.get(api_url, headers=headers) as resp:
                    if resp.status == 401: # Token vanhentunut
                        self.access_token = None
                        continue
                    
                    if resp.status == 200:
                        data = await resp.json()
                        active_streams = {s['user_login'].lower(): s for s in data.get("data", [])}
                        
                        for user in users:
                            user_low = user.lower()
                            key = f"{guild_id}:{user_low}"
                            
                            if user_low in active_streams:
                                s = active_streams[user_low]
                                # Lähetetään jos ei ole jo ilmoitettu TÄSTÄ striimistä
                                if key not in self.sent_notifications or self.sent_notifications[key]['id'] != s['id']:
                                    
                                    hype_text = await self.generoi_hype(s['user_name'], s['game_name'])
                                    
                                    embed = discord.Embed(
                                        title=s['title'],
                                        url=f"https://twitch.tv/{user_low}",
                                        color=0x6441a5,
                                        timestamp=datetime.datetime.now()
                                    )
                                    embed.set_author(name=f"{s['user_name']} on livenä!", icon_url="https://pngimg.com/uploads/twitch/twitch_PNG27.png")
                                    embed.add_field(name="Peli", value=s['game_name'] or "Ei määritetty", inline=True)
                                    embed.add_field(name="Katsojat", value=f"👤 {s['viewer_count']}", inline=True)
                                    
                                    # Thumbnail päivityksellä (estää Discord-välimuistin näyttämästä vanhaa kuvaa)
                                    thumb = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                    embed.set_image(url=f"{thumb}?t={int(datetime.datetime.now().timestamp())}")
                                    
                                    await channel.send(content=f"🔔 {hype_text}", embed=embed)
                                    self.sent_notifications[key] = {'id': s['id']}
                            
                            elif key in self.sent_notifications:
                                # Striimi loppunut, poistetaan muistista
                                self.sent_notifications.pop(key)

    # --- KOMENNOT ---

    @app_commands.command(name="twitch_kanava", description="Aseta kanava johon striimi-ilmoitukset tulevat")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_twitch_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimi-ilmoitukset ohjattu kanavalle {kanava.mention}", ephemeral=True)

    @app_commands.command(name="twitch_lisaa", description="Lisää Twitch-käyttäjä seurantalistalle")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_twitch_user(self, interaction: discord.Interaction, kayttaja: str):
        kayttaja = kayttaja.lower().replace(" ", "")
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"twitch_users": kayttaja}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty **{kayttaja}** seurattaviin striimaajiin!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Striimit(bot))
