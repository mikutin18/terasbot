import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
import datetime

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.twitch_client_id = os.getenv("TWITCH_CLIENT_ID")
        self.twitch_client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None
        self.live_status = {} # Muisti: {(guild_id, username): is_live}
        
        # Käynnistetään automaattinen tarkistus
        self.tarkista_striimit.start()

    def cog_unload(self):
        self.tarkista_striimit.cancel()

    async def hae_token(self):
        """Hakee Twitch API:n vaatiman OAuth-tokenin."""
        url = "https://id.twitch.tv/oauth2/token"
        params = {
            "client_id": self.twitch_client_id,
            "client_secret": self.twitch_client_secret,
            "grant_type": "client_credentials"
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(url, params=params) as resp:
                data = await resp.json()
                self.access_token = data.get("access_token")

    @tasks.loop(seconds=60)
    async def tarkista_striimit(self):
        """Pääsilmukka joka tarkistaa striimaajien tilan."""
        if not self.access_token:
            await self.hae_token()

        # Haetaan kaikki palvelimet, joilla on Twitch-asetukset
        cursor = self.bot.config_col.find({"twitch_users": {"$exists": True}})
        async for config in cursor:
            guild_id = config.get("guild_id")
            channel_id = config.get("twitch_alert_channel")
            usernames = config.get("twitch_users", [])

            if not channel_id or not usernames:
                continue

            channel = self.bot.get_channel(channel_id)
            if not channel:
                continue

            headers = {
                "Client-ID": self.twitch_client_id,
                "Authorization": f"Bearer {self.access_token}"
            }

            # Tarkistetaan käyttäjät (Twitch sallii 100 per kutsu)
            user_params = "&user_login=".join(usernames)
            url = f"https://api.twitch.tv/helix/streams?user_login={user_params}"

            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=headers) as resp:
                        if resp.status == 401:
                            await self.hae_token()
                            continue
                        
                        data = await resp.json()
                        current_streams = {s['user_login'].lower(): s for s in data.get("data", [])}

                        for user in usernames:
                            user_lower = user.lower()
                            is_now_live = user_lower in current_streams
                            was_live = self.live_status.get((guild_id, user_lower), False)

                            if is_now_live and not was_live:
                                s = current_streams[user_lower]
                                embed = discord.Embed(
                                    title=f"🔴 {s['user_name']} aloitti striimin!",
                                    description=f"**{s['title']}**",
                                    url=f"https://twitch.tv/{user_lower}",
                                    color=0x9146FF,
                                    timestamp=discord.utils.utcnow()
                                )
                                embed.add_field(name="Peli", value=f"🎮 {s['game_name']}", inline=True)
                                embed.add_field(name="Katsojia", value=f"👥 {s['viewer_count']}", inline=True)
                                
                                thumb = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                embed.set_image(url=f"{thumb}?t={int(datetime.datetime.now().timestamp())}")
                                
                                await channel.send(content=f"🔔 **{s['user_name']}** on nyt livenä! @everyone", embed=embed)
                            
                            self.live_status[(guild_id, user_lower)] = is_now_live
            except Exception as e:
                print(f"⚠️ Virhe Twitch-tarkistuksessa: {e}")

    @tarkista_striimit.before_loop
    async def before_tarkista(self):
        await self.bot.wait_until_ready()

    # --- KOMENNOT ---

    @app_commands.command(name="twitch_lisaa", description="Lisää Twitch-käyttäjä seurantaan")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def twitch_add(self, interaction: discord.Interaction, kayttaja: str):
        kayttaja = kayttaja.strip().lower()
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"twitch_users": kayttaja}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty `{kayttaja}` seurantalistalle.", ephemeral=True)

    @app_commands.command(name="twitch_poista", description="Poista Twitch-käyttäjä seurannasta")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def twitch_remove(self, interaction: discord.Interaction, kayttaja: str):
        kayttaja = kayttaja.strip().lower()
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$pull": {"twitch_users": kayttaja}}
        )
        # Siivotaan myös muistista, ettei jää kummittelemaan jos lisätään heti takaisin
        if (interaction.guild.id, kayttaja) in self.live_status:
            del self.live_status[(interaction.guild.id, kayttaja)]
            
        await interaction.response.send_message(f"🗑️ Poistettu `{kayttaja}` seurantalistalta.", ephemeral=True)

    @app_commands.command(name="twitch_kanava", description="Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def twitch_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_alert_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ilmoitukset lähetetään kanavalle {kanava.mention}", ephemeral=True)

    @app_commands.command(name="twitch_lista", description="Näytä seurattavat striimaajat")
    async def twitch_list(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        users = config.get("twitch_users", []) if config else []
        
        if not users:
            return await interaction.response.send_message("❌ Ei seurattavia striimaajia.", ephemeral=True)
        
        lista = "\n".join([f"• {u}" for u in users])
        await interaction.response.send_message(f"📺 **Seurattavat striimaajat:**\n{lista}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Striimit(bot))
