import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
import datetime
import asyncio

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.twitch_client_id = os.getenv("TWITCH_CLIENT_ID")
        self.twitch_client_secret = os.getenv("TWITCH_CLIENT_SECRET")
        self.access_token = None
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
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, params=params) as resp:
                    data = await resp.json()
                    self.access_token = data.get("access_token")
        except Exception as e:
            print(f"❌ Virhe hakeessa Twitch-tokenia: {e}")

    async def generoi_hype(self, nimi, peli, otsikko):
        """Pyytää Geminiltä lyhyen ja innostavan ilmoitustekstin."""
        if not hasattr(self.bot, 'ai') or self.bot.ai is None:
            return f"🔔 **{nimi}** on nyt livenä!"

        prompt = (
            f"Kirjoita lyhyt, innostava ja hauska Discord-ilmoitus (max 2 lausetta) "
            f"striimaajalle {nimi}, joka pelaa peliä {peli}. Striimin otsikko on: '{otsikko}'. "
            f"Käytä huumoria ja emojeita. Vastaa vain ilmoitustekstillä suomeksi."
        )

        try:
            # Käytetään vakaata mallia 1.5-flash
            response = await asyncio.to_thread(
                self.bot.ai.models.generate_content,
                model="gemini-1.5-flash",
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            print(f"❌ Gemini-hype virhe (striimit): {e}")
            return f"🔔 **{nimi}** hyppäsi juuri linjoille!"

    @tasks.loop(seconds=60)
    async def tarkista_striimit(self):
        """Pääsilmukka striimien seurantaan."""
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

            if not usernames: continue
            user_params = "&user_login=".join(usernames)
            url = f"https://api.twitch.tv/helix/streams?user_login={user_params}"

            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=headers) as resp:
                        if resp.status == 401:
                            await self.hae_token()
                            continue
                            
                        data = await resp.json()
                        current_live = {s['user_login'].lower(): s for s in data.get("data", [])}

                        for user_l in usernames:
                            is_now_live = user_l in current_live
                            was_live = db_status.get(user_l, {}).get("is_live", False)
                            
                            # Etsitään jäsen roolia varten
                            member = discord.utils.find(lambda m: user_l in m.display_name.lower() or user_l in m.name.lower(), guild.members)

                            # 1. STRIIMI ALKOI
                            if is_now_live and not was_live:
                                s = current_live[user_l]
                                hype_teksti = await self.generoi_hype(s['user_name'], s['game_name'], s['title'])

                                embed = discord.Embed(
                                    title=f"🔴 {s['user_name']} aloitti lähetyksen!",
                                    description=f"### {s['title']}",
                                    url=f"https://twitch.tv/{user_l}",
                                    color=0x9146FF,
                                    timestamp=discord.utils.utcnow()
                                )
                                embed.add_field(name="🎮 Peli", value=s['game_name'], inline=True)
                                embed.add_field(name="👥 Katsojat", value=str(s['viewer_count']), inline=True)
                                
                                thumb = s['thumbnail_url'].replace("{width}", "1280").replace("{height}", "720")
                                embed.set_image(url=f"{thumb}?t={int(datetime.datetime.now().timestamp())}")
                                
                                view = discord.ui.View()
                                view.add_item(discord.ui.Button(label="Hyppää mukaan", url=f"https://twitch.tv/{user_l}"))

                                if channel:
                                    msg = await channel.send(content=f"{hype_teksti} @everyone", embed=embed, view=view)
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

                        # Päivitetään välimuisti
                        await self.bot.config_col.update_one(
                            {"guild_id": guild_id},
                            {"$set": {"live_cache": db_status}}
                        )
            except Exception as e:
                print(f"⚠️ Twitch-virhe: {e}")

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

    @app_commands.command(name="twitch_rooli", description="Aseta rooli joka annetaan livenä oleville")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def set_twitch_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_role_id": str(rooli.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: {rooli.mention}", ephemeral=True)

    @app_commands.command(name="twitch_lista", description="Näytä seurattavat striimaajat")
    async def twitch_list(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        users = config.get("twitch_users", []) if config else []
        if not users: return await interaction.response.send_message("❌ Ei seurattavia striimaajia.", ephemeral=True)
        lista = "\n".join([f"• {u}" for u in users])
        await interaction.response.send_message(f"📺 **Seurattavat striimaajat:**\n{lista}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Striimit(bot))
