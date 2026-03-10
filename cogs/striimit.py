import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import os
import json

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_streams = {}
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.check_loop.start()

    def cog_unload(self):
        self.check_loop.cancel()

    async def hanki_ai_teksti(self, prompt):
        """Suora HTTP-kutsu ilman viallisia kirjastoja."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
        headers = {'Content-Type': 'application/json'}
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['candidates'][0]['content']['parts'][0]['text']
        except Exception as e:
            print(f"Suora AI-virhe: {e}")
        return None

    @tasks.loop(minutes=1)
    async def check_loop(self):
        # ... (Twitch-logiikka pysyy samana kuin aiemmin) ...
        # (Käytä aiempaa Twitch-koodia tässä välissä)
        pass

    async def announce_live(self, g_id, d):
        conf = await self.bot.config_col.find_one({"guild_id": g_id})
        ch_id = conf.get("striimi_ilmoitus_kanava") if conf else None
        if not ch_id: return
        channel = self.bot.get_channel(int(ch_id)) or await self.bot.fetch_channel(int(ch_id))
        
        user_name = d['user_name']
        prompt = f"Kirjoita lyhyt, innostava Discord-ilmoitus striimaajalle {user_name}. Suomeksi, käytä emojeita."
        
        # Kutsutaan suoraa funktiota
        ai_teksti = await self.hanki_ai_teksti(prompt)
        promo_teksti = ai_teksti if ai_teksti else f"🔴 {user_name} on livenä! Tervetuloa!"

        e = discord.Embed(title=f"🎬 {user_name} on livenä!", description=promo_teksti, url=f"https://twitch.tv/{d['user_login']}", color=0x9146FF)
        e.add_field(name="Peli", value=d.get('game_name', 'Tuntematon'), inline=True)
        e.set_image(url=d['thumbnail_url'].replace("{width}","1280").replace("{height}","720"))
        await channel.send(content="@everyone", embed=e)

async def setup(bot):
    await bot.add_cog(Striimit(bot))
