import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
import asyncio
import datetime
import re

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client_id = os.getenv("TWITCH_CLIENT_ID")
        self.client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None
        # Tallennetun datan muoto: { "guild_id:user": {"id": "123", "start": datetime} }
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
        except Exception as e:
            print(f"❌ Virhe tokenin haussa: {e}")

    async def generoi_hype(self, nimi, peli, otsikko):
        if not hasattr(self.bot, 'ai') or self.bot.ai is None:
            return f"🔔 **{nimi}** on livenä: {peli}!"

        prompt = (
            f"Kirjoita sähäkkä Discord-ilmoitus. Striimaaja: {nimi}, Peli: {peli}, Otsikko: '{otsikko}'. "
            f"Vastaa vain tekstillä, max 100 merkkiä. Ole innostunut!"
        )
        try:
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model=self.bot.ai_malli,
                contents=prompt,
                config={'temperature': 0.8, 'max_output_tokens': 50}
            )
            if response and response.text:
                return response.text.strip().replace('"', '')
        except: pass
        return f"🔥 **{nimi}** on livenä! Pelaamassa: **{peli}**."

    @tasks.loop(minutes=3)
    async def twitch_loop(self):
        await self.bot.wait_until_ready()
        if not self.access_token: await self.get_access_token()
        if not self.access_token or not hasattr(self.bot, 'config_col'): return

        cursor = self.bot.config_col.find({
            "twitch_users": {"$exists": True, "$not": {"$size": 0}}, 
            "twitch_channel": {"$exists": True}
        })
        
        async with aiohttp.ClientSession() as session:
            async for config in cursor:
                guild_id = config.get("guild_id")
                try:
                    channel = self.bot.get_channel(int(config["twitch_channel"]))
                    if not channel: continue
                except: continue

                headers = {"Client-ID": self.client_id, "Authorization": f"Bearer {self.access_token}"}

                for user in config.get("twitch_users", []):
                    api_url = f"https://api.twitch.tv/helix/streams?user_login={user}"
                    try:
                        async with session.get(api_url, headers=headers) as resp:
                            if resp.status == 200:
                                d = await resp.json()
                                streams = d.get("data", [])
                                key = f"{guild_id}:{user.lower()}"
                                
                                if streams:
                                    s = streams[0]
                                    # Jos striimi on uusi tai ID on vaihtunut
                                    if key not in self.sent_notifications or self.sent_notifications[key]['id'] != s['id']:
                                        hype = await self.generoi_hype(s['user_name'], s['game_name'], s['title'])
                                        
                                        embed = discord.Embed(title=hype, url=f"https://twitch.tv/{user}", color=0x6441a5, timestamp=discord.utils.utcnow())
                                        embed.add_field(name="Peli", value=s['game_name'] or "Muu", inline=True)
                                        embed.add_field(name="Katsojat", value=str(s['viewer_count']), inline=True)
                                        t_url = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                        embed.set_image(url=f"{t_url}?t={int(datetime.datetime.now().timestamp())}")
                                        
                                        await channel.send(embed=embed)
                                        # Tallennetaan striimin ID ja alkamisaika
                                        self.sent_notifications[key] = {
                                            'id': s['id'],
                                            'start': datetime.datetime.now(datetime.timezone.utc),
                                            'user_name': s['user_name']
                                        }
                                else:
                                    # Striimi on loppunut, lähetetään kooste
                                    if key in self.sent_notifications:
                                        info = self.sent_notifications[key]
                                        loppu_aika = datetime.datetime.now(datetime.timezone.utc)
                                        kesto = loppu_aika - info['start']
                                        
                                        tunnit, loppu = divmod(int(kesto.total_seconds()), 3600)
                                        minuutit, _ = divmod(loppu, 60)
                                        
                                        kesto_str = f"{tunnit}h {minuutit}min" if tunnit > 0 else f"{minuutit}min"
                                        
                                        embed = discord.Embed(
                                            description=f"🔴 **{info['user_name']}** lopetti striimin.",
                                            color=0x2f3136
                                        )
                                        embed.set_footer(text=f"Kesto: {kesto_str}")
                                        await channel.send(embed=embed)
                                        
                                        self.sent_notifications.pop(key)
                            elif resp.status == 401:
                                self.access_token = None
                    except Exception as e:
                        print(f"❌ Twitch-virhe ({user}): {e}")

    # Slash-komennot pysyvät samoina...
    tw_grp = app_commands.Group(name="twitch", description="Striimi-ilmoitukset")

    @tw_grp.command(name="aseta_kanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"twitch_channel": str(kanava.id)}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}")

    @tw_grp.command(name="lisää")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_u(self, interaction: discord.Interaction, käyttäjä: str):
        u = käyttäjä.lower().strip()
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$addToSet": {"twitch_users": u}}, upsert=True)
        await interaction.response.send_message(f"✅ **{u}** lisätty!")

    @tw_grp.command(name="poista")
    @app_commands.checks.has_permissions(administrator=True)
    async def rem_u(self, interaction: discord.Interaction, käyttäjä: str):
        u = käyttäjä.lower().strip()
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$pull": {"twitch_users": u}})
        await interaction.response.send_message(f"❌ **{u}** poistettu.")

async def setup(bot):
    await bot.add_cog(Striimit(bot))
