import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
from aiohttp import web
import os
import asyncio

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client_id = os.getenv("TWITCH_ID")
        self.client_secret = os.getenv("TWITCH_SECRET")
        self.webhook_secret = "terasbot_secret_123" # Vähintään 10 merkkiä
        self.app_url = os.getenv("APP_URL")
        self.access_token = None
        self.session = aiohttp.ClientSession()
        
        # Käynnistetään webhook-palvelin taustalle
        self.bot.loop.create_task(self.start_webhook_server())

    async def get_access_token(self):
        url = f"https://id.twitch.tv/oauth2/token?client_id={self.client_id}&client_secret={self.client_secret}&grant_type=client_credentials"
        async with self.session.post(url) as resp:
            data = await resp.json()
            self.access_token = data.get("access_token")

    async def start_webhook_server(self):
        app = web.Application()
        app.router.add_post('/twitch/webhook', self.twitch_webhook_handler)
        runner = web.AppRunner(app)
        await runner.setup()
        # Railway PORT tai oletus 8080
        port = int(os.getenv("PORT", 8080))
        site = web.TCPSite(runner, '0.0.0.0', port)
        await site.start()
        print(f"✅ Webhook-palvelin livenä: {self.app_url}/twitch/webhook")

    async def twitch_webhook_handler(self, request):
        # Twitchin varmistus (Challenge)
        if request.headers.get("Twitch-Eventsub-Message-Type") == "webhook_callback_verification":
            data = await request.json()
            return web.Response(text=data['challenge'])

        # Jos viesti on ilmoitus striimin alkamisesta
        data = await request.json()
        if data.get('subscription', {}).get('type') == 'stream.online':
            name = data['event']['broadcaster_user_name']
            await self.send_live_notification(name)
            
        return web.Response(status=200)

    async def send_live_notification(self, name):
        # Haetaan kaikki killat, jotka seuraavat tätä striimaajaa
        cursor = self.bot.config_col.find({"twitch_channels": name.lower()})
        async for config in cursor:
            channel_id = config.get("twitch_channel_id")
            if not channel_id: continue
            
            channel = self.bot.get_channel(int(channel_id))
            if channel:
                embed = discord.Embed(
                    title=f"🔴 {name} on nyt LIVENÄ!",
                    url=f"https://twitch.tv/{name}",
                    color=0x9146FF
                )
                # Lisätään automaattinen esikatselukuva
                embed.set_image(url=f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{name.lower()}-1280x720.jpg")
                await channel.send(content=f"@everyone {name} aloitti striimin!", embed=embed)

    @app_commands.command(name="twitch_lisaa", description="💜 Lisää Twitch-käyttäjä viiveettömään seurantaan")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        nimi = nimi.lower()
        
        if not self.access_token:
            await self.get_access_token()

        headers = {
            "Client-ID": self.client_id, 
            "Authorization": f"Bearer {self.access_token}"
        }
        
        # 1. Haetaan Twitch-käyttäjän ID
        async with self.session.get(f"https://api.twitch.tv/helix/users?login={nimi}", headers=headers) as resp:
            user_data = await resp.json()
            if not user_data.get('data'):
                return await interaction.followup.send(f"❌ Käyttäjää **{nimi}** ei löytynyt.")
            user_id = user_data['data'][0]['id']

        # 2. Tehdään EventSub-tilaus
        sub_data = {
            "type": "stream.online",
            "version": "1",
            "condition": {"broadcaster_user_id": user_id},
            "transport": {
                "method": "webhook",
                "callback": f"{self.app_url}/twitch/webhook",
                "secret": self.webhook_secret
            }
        }
        
        async with self.session.post("https://api.twitch.tv/helix/eventsub/subscriptions", json=sub_data, headers=headers) as resp:
            if resp.status in [200, 202]:
                # TALLENNUS TIETOKANTAAN
                await self.bot.config_col.update_one(
                    {"guild_id": interaction.guild.id},
                    {"$addToSet": {"twitch_channels": nimi}},
                    upsert=True
                )
                await interaction.followup.send(f"✅ **{nimi}** lisätty viiveettömään seurantaan!")
            else:
                # TARKKA VIRHEILMOITUS JOS EPÄONNISTUU
                error_body = await resp.text()
                print(f"Twitch API virhe: {error_body}")
                await interaction.followup.send(f"❌ Twitch-yhteysvirhe: `{resp.status}`. Tarkista APP_URL.")

    @app_commands.command(name="twitch_lista", description="📜 Näytä kaikki seurattavat Twitch-kanavat")
    async def twitch_list(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        kanavat = config.get("twitch_channels", []) if config else []
        
        if not kanavat:
            return await interaction.response.send_message("Ei seurattavia kanavia tässä palvelimessa.")
        
        await interaction.response.send_message(f"Seurattavat Twitch-kanavat: **{', '.join(kanavat)}**")

    @app_commands.command(name="twitch_tyhjenna", description="🗑️ Tyhjennä koko Twitch-lista")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_clear(self, interaction: discord.Interaction):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_channels": []}}
        )
        await interaction.response.send_message("✅ Twitch-lista tyhjennetty.")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
