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
        self.groq_key = os.getenv("GROQ_API_KEY")
        self.access_token = None
        self.sent_notifications = {} # Muistissa: {f"{guild_id}:{user}": stream_id}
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
                        return True
        except Exception as e:
            print(f"❌ Twitch Token Virhe: {e}")
        return False

    async def generoi_hype(self, nimi, peli):
        """Käyttää Groq/Llamaa luomaan innostavan ilmoitustekstin."""
        if not self.groq_key:
            return f"🔥 **{nimi}** on nyt livenä pelaamassa peliä **{peli}**!"

        prompt = f"Kirjoita yksi erittäin lyhyt, innostava ja hauska Discord-ilmoitus, jossa kerrotaan että {nimi} on livenä pelaamassa peliä {peli}. Käytä emojeita!"
        headers = {
            "Authorization": f"Bearer {self.groq_key.strip()}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.8
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content'].strip()
        except:
            pass
        return f"🔥 **{nimi}** on nyt livenä! Tule mukaan katsomaan!"

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        """Päälooppi joka tarkistaa striimaajat."""
        await self.bot.wait_until_ready()
        if not self.client_id or not self.client_secret: return
        
        if not self.access_token:
            success = await self.get_access_token()
            if not success: return

        # Etsitään kaikki guildit, joilla on seurattavia
        cursor = self.bot.config_col.find({"twitch_users": {"$exists": True, "$not": {"$size": 0}}})
        
        async with aiohttp.ClientSession() as session:
            async for config in cursor:
                guild_id = config.get("guild_id")
                channel_id = config.get("twitch_channel")
                users = config.get("twitch_users", [])
                
                if not channel_id or not users: continue
                channel = self.bot.get_channel(int(channel_id))
                if not channel: continue

                headers = {
                    "Client-ID": self.client_id, 
                    "Authorization": f"Bearer {self.access_token}"
                }
                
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
                                # Ilmoitetaan vain jos striimi on uusi tai ID vaihtunut
                                if key not in self.sent_notifications or self.sent_notifications[key] != s['id']:
                                    
                                    hype_text = await self.generoi_hype(s['user_name'], s['game_name'])
                                    
                                    embed = discord.Embed(
                                        title=s['title'],
                                        url=f"https://twitch.tv/{user_low}",
                                        color=0x6441a5,
                                        timestamp=discord.utils.utcnow()
                                    )
                                    embed.set_author(name=f"{s['user_name']} on livenä!", icon_url="https://pngimg.com/uploads/twitch/twitch_PNG27.png")
                                    embed.add_field(name="Peli", value=s['game_name'] or "Ei määritetty", inline=True)
                                    embed.add_field(name="Katsojat", value=f"👤 {s['viewer_count']}", inline=True)
                                    
                                    # Thumbnail ja välimuistin ohitus
                                    thumb = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                    embed.set_image(url=f"{thumb}?t={int(datetime.datetime.now().timestamp())}")
                                    
                                    await channel.send(content=f"🔔 {hype_text}", embed=embed)
                                    self.sent_notifications[key] = s['id']
                                    print(f"🎬 Ilmoitus lähetetty: {user_low} @ {guild_id}")
                            
                            elif key in self.sent_notifications:
                                # Striimi loppunut
                                self.sent_notifications.pop(key)

    # --- KOMENNOT ---

    @app_commands.command(name="twitch_kanava", description="Aseta kanava striimi-ilmoituksille")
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
        kayttaja = kayttaja.lower().strip()
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"twitch_users": kayttaja}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty **{kayttaja}** seurattaviin!", ephemeral=True)

    @app_commands.command(name="twitch_lista", description="Näytä kaikki palvelimella seurattavat Twitch-käyttäjät")
    @app_commands.checks.has_permissions(administrator=True)
    async def list_twitch_users(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        
        if not config or "twitch_users" not in config or not config["twitch_users"]:
            return await interaction.followup.send("❌ Tällä palvelimella ei ole seurattavia käyttäjiä.")
        
        users = config["twitch_users"]
        kanava_id = config.get("twitch_channel")
        kanava_teksti = f"<#{kanava_id}>" if kanava_id else "Ei asetettu"

        lista_str = "\n".join([f"• {user}" for user in sorted(users)])
        
        embed = discord.Embed(
            title="📺 Seurattavat Twitch-kanavat",
            description=f"Ilmoituskanava: {kanava_teksti}\n\n**Käyttäjät:**\n{lista_str}",
            color=0x6441a5
        )
        embed.set_footer(text=f"Yhteensä {len(users)} käyttäjää")
        
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="twitch_poista", description="Poista Twitch-käyttäjä seurantalistalta")
    @app_commands.checks.has_permissions(administrator=True)
    async def remove_twitch_user(self, interaction: discord.Interaction, kayttaja: str):
        await interaction.response.defer(ephemeral=True)
        kayttaja = kayttaja.lower().strip()
        
        result = await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$pull": {"twitch_users": kayttaja}}
        )
        
        if result.modified_count > 0:
            key = f"{interaction.guild.id}:{kayttaja}"
            if key in self.sent_notifications:
                self.sent_notifications.pop(key)
            await interaction.followup.send(f"✅ **{kayttaja}** poistettu seurannasta.")
        else:
            await interaction.followup.send(f"❌ Käyttäjää **{kayttaja}** ei löytynyt listalta.")

async def setup(bot):
    await bot.add_cog(Striimit(bot))
