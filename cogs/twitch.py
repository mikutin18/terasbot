import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
from aiohttp import web
import os

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Luetaan Railwayn ympäristömuuttujat
        self.client_id = os.environ.get("TWITCH_ID")
        self.client_secret = os.environ.get("TWITCH_SECRET")
        self.base_url = os.environ.get("APP_URL") 
        self.secret_token = "terasbot_webhook_secret_2026"
        
        self.access_token = None
        # Käynnistetään Webhook-palvelin taustalla
        self.bot.loop.create_task(self.start_webhook_server())

    async def get_access_token(self):
        """Hakee Twitch API -pääsyavaimen."""
        url = f"https://id.twitch.tv/oauth2/token?client_id={self.client_id}&client_secret={self.client_secret}&grant_type=client_credentials"
        async with aiohttp.ClientSession() as session:
            async with session.post(url) as resp:
                data = await resp.json()
                self.access_token = data.get("access_token")

    async def start_webhook_server(self):
        """Käynnistää Railway-yhteensopivan Webhook-palvelimen porttiin 8080."""
        app = web.Application()
        app.router.add_post('/callback', self.twitch_webhook_handler)
        
        port = int(os.environ.get("PORT", 8080))
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', port)
        await site.start()
        print(f"🌐 Twitch Webhook-palvelin livenä portissa {port}")

    async def twitch_webhook_handler(self, request):
        """Käsittelee Twitchin lähettämät reaaliaikaiset ilmoitukset (Eventsub)."""
        if request.headers.get("Twitch-Eventsub-Message-Type") == "webhook_callback_verification":
            data = await request.json()
            return web.Response(text=data['challenge'])

        data = await request.json()
        
        if data.get('subscription', {}).get('type') == 'stream.online':
            twitch_name = data['event']['broadcaster_user_login']
            display_name = data['event']['broadcaster_user_name']
            
            # Etsitään kaikki palvelimet, jotka seuraavat tätä käyttäjää
            cursor = self.bot.db.twitch_users.find({"twitch_name": twitch_name.lower()})
            async for entry in cursor:
                config = await self.bot.config_col.find_one({"guild_id": entry['guild_id']})
                if config and "twitch_channel_id" in config:
                    channel = self.bot.get_channel(int(config["twitch_channel_id"]))
                    if channel:
                        embed = discord.Embed(
                            title=f"🔴 {display_name} ON NYT LIVENÄ!",
                            description=f"Striimi on käynnissä! Katso tästä: https://twitch.tv/{twitch_name}",
                            color=0x6441a5
                        )
                        embed.set_thumbnail(url="https://pngimg.com/uploads/twitch/twitch_PNG27.png")
                        await channel.send(content=f"@everyone **{display_name}** aloitti striimin!", embed=embed)

        return web.Response(status=200)

    # --- SLASH KOMENNOT (4 KPL) ---

    @app_commands.command(name="twitch_lista", description="📜 Näytä kaikki seurattavat Twitch-kanavat")
    async def twitch_list(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=False)
        cursor = self.bot.db.twitch_users.find({"guild_id": interaction.guild.id})
        users = await cursor.to_list(length=100)
        
        if not users:
            return await interaction.followup.send("📜 Seurattavat kanavat: **(Lista tyhjä)**")
        
        lista_teksti = "\n".join([f"• {u['twitch_name']}" for u in users])
        embed = discord.Embed(
            title="💜 Seurattavat Twitch-kanavat",
            description=lista_teksti,
            color=0x6441a5
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="twitch_lisaa", description="➕ Lisää kanava reaaliaikaiseen seurantaan")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer(ephemeral=True)
        if not self.access_token: await self.get_access_token()

        headers = {
            "Client-ID": self.client_id,
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(f"https://api.twitch.tv/helix/users?login={nimi.lower()}", headers=headers) as r:
                u_data = await r.json()
                if not u_data.get('data'):
                    return await interaction.followup.send("❌ Käyttäjää ei löytynyt Twitchistä.")
                user_id = u_data['data'][0]['id']

            await self.bot.db.twitch_users.update_one(
                {"guild_id": interaction.guild.id, "twitch_name": nimi.lower()},
                {"$set": {"user_id": user_id}}, upsert=True
            )

            # Tilataan Twitchin Eventsub-ilmoitus
            sub_data = {
                "type": "stream.online",
                "version": "1",
                "condition": {"broadcaster_user_id": user_id},
                "transport": {
                    "method": "webhook",
                    "callback": f"{self.base_url}/callback",
                    "secret": self.secret_token
                }
            }
            await session.post("https://api.twitch.tv/helix/eventsub/subscriptions", headers=headers, json=sub_data)
            await interaction.followup.send(f"✅ **{nimi}** lisätty seurantaan ja Webhook aktivoitu!")

    @app_commands.command(name="twitch_poista", description="➖ Poista kanava seurannasta")
    async def twitch_remove(self, interaction: discord.Interaction, nimi: str):
        result = await self.bot.db.twitch_users.delete_one(
            {"guild_id": interaction.guild.id, "twitch_name": nimi.lower()}
        )
        if result.deleted_count > 0:
            await interaction.response.send_message(f"🗑️ Kanava **{nimi}** poistettu tietokannasta.")
        else:
            await interaction.response.send_message(f"❌ Kanavaa ei löytynyt.", ephemeral=True)

    @app_commands.command(name="twitch_tyhjenna", description="🧹 Tyhjennä koko seurantalista")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_clear(self, interaction: discord.Interaction):
        await self.bot.db.twitch_users.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("🧹 Kaikki tämän palvelimen Twitch-seurannat on poistettu.")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
