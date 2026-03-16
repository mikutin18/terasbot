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
        self.sent_notifications = {}
        
        self.twitch_loop.start()

    def cog_unload(self):
        self.twitch_loop.cancel()

    async def get_access_token(self):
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
                        print("🔑 Twitch Access Token päivitetty.")
                    else:
                        print(f"❌ Twitch-auth virhe: {resp.status}")
        except Exception as e:
            print(f"❌ Virhe tokenin haussa: {e}")

    async def generoi_hype(self, nimi, peli, otsikko):
        """Generoi optimoidun ja lyhyen striimi-ilmoituksen."""
        if not hasattr(self.bot, 'ai') or self.bot.ai is None:
            return f"🔔 **{nimi}** on livenä: {peli}!"

        # Optimoitu ja tiukka ohjeistus
        prompt = (
            f"Kirjoita yksi erittäin lyhyt ja sähäkkä Discord-ilmoitus suomeksi.\n"
            f"Striimaaja: {nimi}\n"
            f"Peli: {peli}\n"
            f"Otsikko: '{otsikko}'\n\n"
            f"OHJEET:\n"
            f"1. Poimi otsikosta tärkeimmät asiat (esim. arvonta, uusi peli, subathon).\n"
            f"2. Pituus maksimissaan 120 merkkiä.\n"
            f"3. Käytä 1-2 aiheeseen sopivaa emojia.\n"
            f"4. Vastaa VAIN ilmoitustekstillä."
        )
        
        try:
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model=self.bot.ai_malli,
                contents=prompt,
                config={
                    'temperature': 0.8,
                    'max_output_tokens': 60
                }
            )
            
            if response and response.text:
                # Poistetaan mahdolliset AI:n lisäämät lainausmerkit
                hype_teksti = response.text.strip().replace('"', '')
                return hype_teksti
                
        except Exception as e:
            print(f"❌ Striimi-hype epäonnistui: {e}")
        
        return f"🔥 **{nimi}** on livenä! Pelaamassa: **{peli}**. Tule mukaan! 🚀"

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        await self.bot.wait_until_ready()
        if not self.access_token: await self.get_access_token()
        if not self.access_token or not hasattr(self.bot, 'config_col'): return

        cursor = self.bot.config_col.find({
            "twitch_users": {"$exists": True, "$not": {"$size": 0}}, 
            "twitch_channel": {"$exists": True}
        })
        
        async for config in cursor:
            guild_id = config.get("guild_id")
            try:
                channel = self.bot.get_channel(int(config["twitch_channel"]))
            except: continue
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
                    print(f"❌ Twitch-virhe ({user}): {e}")

    tw_grp = app_commands.Group(name="twitch", description="Striimi-ilmoitukset")

    @tw_grp.command(name="aseta_kanava", description="Aseta ilmoituskanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    @tw_grp.command(name="lisää", description="Lisää striimaaja seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_u(self, interaction: discord.Interaction, käyttäjä: str):
        u = käyttäjä.lower().strip()
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$addToSet": {"twitch_users": u}}, upsert=True)
        await interaction.response.send_message(f"✅ **{u}** lisätty!")

    @tw_grp.command(name="poista", description="Poista striimaaja")
    @app_commands.checks.has_permissions(administrator=True)
    async def rem_u(self, interaction: discord.Interaction, käyttäjä: str):
        u = käyttäjä.lower().strip()
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$pull": {"twitch_users": u}})
        await interaction.response.send_message(f"❌ **{u}** poistettu.")

    @tw_grp.command(name="lista", description="Näytä seurattavat")
    async def list_u(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        users = config.get("twitch_users", []) if config else []
        if not users: return await interaction.response.send_message("Lista on tyhjä.")
        await interaction.response.send_message("📺 **Seurannassa:**\n" + "\n".join([f"• {u}" for u in users]))

async def setup(bot):
    await bot.add_cog(Striimit(bot))
