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
        self.tarkista_striimit.start()

    async def hae_token(self):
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
        if not self.access_token:
            await self.hae_token()

        cursor = self.bot.config_col.find({"twitch_users": {"$exists": True}})
        async for config in cursor:
            guild_id = config.get("guild_id")
            channel_id = config.get("twitch_alert_channel")
            role_id = config.get("twitch_role_id")
            usernames = config.get("twitch_users", [])
            
            guild = self.bot.get_guild(guild_id)
            if not guild or not channel_id: continue
            
            channel = guild.get_channel(channel_id)
            role = guild.get_role(int(role_id)) if role_id else None
            db_status = config.get("live_cache", {})

            headers = {
                "Client-ID": self.twitch_client_id,
                "Authorization": f"Bearer {self.access_token}"
            }

            user_params = "&user_login=".join(usernames)
            url = f"https://api.twitch.tv/helix/streams?user_login={user_params}"

            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=headers) as resp:
                        data = await resp.json()
                        current_live = {s['user_login'].lower(): s for s in data.get("data", [])}

                        for user_l in usernames:
                            is_now_live = user_l in current_live
                            was_live = db_status.get(user_l, {}).get("is_live", False)

                            # --- ETSI JÄSEN (Roolia varten) ---
                            member = None
                            if role:
                                # Oletetaan että Twitch-nimi tai osa siitä on Discordin nimessä/nicknameissä
                                # tai voimme hakea jäsenen jos olet tallentanut Discord ID:t (kehittyneempi versio)
                                member = discord.utils.find(lambda m: user_l in m.display_name.lower(), guild.members)

                            # 1. STRIIMI ALKOI
                            if is_now_live and not was_live:
                                s = current_live[user_l]
                                embed = discord.Embed(
                                    title=f"🔴 {s['user_name']} on nyt livenä!",
                                    description=f"### {s['title']}",
                                    url=f"https://twitch.tv/{user_l}",
                                    color=0x9146FF
                                )
                                embed.add_field(name="🎮 Peli", value=s['game_name'], inline=True)
                                embed.add_field(name="👥 Katsojat", value=str(s['viewer_count']), inline=True)
                                
                                thumb = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                embed.set_image(url=f"{thumb}?t={int(datetime.datetime.now().timestamp())}")
                                
                                view = discord.ui.View()
                                view.add_item(discord.ui.Button(label="Avaa Striimi", url=f"https://twitch.tv/{user_l}"))

                                if channel:
                                    msg = await channel.send(content=f"📣 **{s['user_name']}** striimaa! @everyone", embed=embed, view=view)
                                    db_status[user_l] = {"is_live": True, "msg_id": msg.id}

                                if member and role:
                                    try: await member.add_roles(role)
                                    except: pass

                            # 2. STRIIMI LOPPUI
                            elif not is_now_live and was_live:
                                msg_id = db_status.get(user_l, {}).get("msg_id")
                                if msg_id and channel:
                                    try:
                                        m = await channel.fetch_message(msg_id)
                                        await m.delete()
                                    except: pass
                                
                                if member and role:
                                    try: await member.remove_roles(role)
                                    except: pass
                                    
                                db_status[user_l] = {"is_live": False, "msg_id": None}

                        await self.bot.config_col.update_one(
                            {"guild_id": guild_id},
                            {"$set": {"live_cache": db_status}}
                        )
            except Exception as e:
                print(f"Twitch Loop Error: {e}")

    # --- KOMENTO ROOLIN ASETTAMISEKSI ---
    @app_commands.command(name="twitch_rooli", description="Aseta rooli joka annetaan livenä oleville")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def set_twitch_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_role_id": str(rooli.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: {rooli.mention}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Striimit(bot))
