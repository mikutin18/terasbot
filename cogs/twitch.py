import discord
from discord.ext import commands, tasks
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
        self.webhook_secret = "terasbot_secret_123" # Voit keksiä oman
        self.app_url = os.getenv("APP_URL")
        self.access_token = None
        self.session = aiohttp.ClientSession()
        
        # Käynnistetään webhook-palvelin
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
        site = web.TCPSite(runner, '0.0.0.0', int(os.getenv("PORT", 8080)))
        await site.start()
        print(f"✅ Webhook-palvelin livenä osoitteessa: {self.app_url}/twitch/webhook")

    async def twitch_webhook_handler(self, request):
        # Twitch lähettää varmistuskyselyn (Challenge)
        data = await request.json()
        if request.headers.get("Twitch-Eventsub-Message-Type") == "webhook_callback_verification":
            return web.Response(text=data['challenge'])

        # Jos striimi alkaa
        if data.get('subscription', {}).get('type') == 'stream.online':
            broadcaster_name = data['event']['broadcaster_user_name']
            await self.send_live_notification(broadcaster_name)
            
        return web.Response(status=200)

    async def send_live_notification(self, name):
        # Haetaan kanavan asetukset tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": {"$exists": True}}) # Hakee ekan löydetyn killan testiksi
        if not config or "twitch_channel_id" not in config:
            return

        channel = self.bot.get_channel(int(config["twitch_channel_id"]))
        if channel:
            embed = discord.Embed(
                title=f"🔴 {name} on nyt LIVENÄ!",
                url=f"https://twitch.tv/{name}",
                color=0x9146FF
            )
            embed.set_image(url=f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{name.lower()}-1280x720.jpg")
            await channel.send(content=f"@everyone {name} aloitti striimin!", embed=embed)

    @app_commands.command(name="twitch_lisaa", description="💜 Lisää Twitch-käyttäjä viiveettömään seurantaan")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await interaction.response.defer()
        
        if not self.access_token:
            await self.get_access_token()

        # 1. Haetaan käyttäjän ID
        headers = {"Client-ID": self.client_id, "Authorization": f"Bearer {self.access_token}"}
        async with self.session.get(f"https://api.twitch.tv/helix/users?login={nimi}", headers=headers) as resp:
            user_data = await resp.json()
            if not user_data.get('data'):
                return await interaction.followup.send("❌ Käyttäjää ei löytynyt.")
            user_id = user_data['data'][0]['id']

        # 2. Tilataan EventSub-ilmoitus (Stream Online)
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
                await interaction.followup.send(f"✅ **{nimi}** lisätty viiveettömään seurantaan! [EventSub active]")
            else:
                error_msg = await resp.text()
                await interaction.followup.send(f"❌ Virhe tilauksessa: {error_msg}")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
