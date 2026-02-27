import time
import asyncio
import discord
from discord.ext import commands, tasks
from discord import app_commands
from curl_cffi.requests import AsyncSession
import logging

logger = logging.getLogger('terasbot')

def laske_kesto(aloitusaika):
    if not aloitusaika: return "0min"
    kulunut = time.time() - aloitusaika
    t = int(kulunut // 3600)
    m = int((kulunut % 3600) // 60)
    return f"{t}h {m}min" if t > 0 else f"{m}min"

async def tarkista_kick_api(nimi):
    async with AsyncSession(impersonate="chrome110") as s:
        try:
            r = await s.get(f"https://kick.com/api/v1/channels/{nimi}")
            if r.status_code == 200:
                d = r.json()
                if d.get("livestream"):
                    ls = d["livestream"]
                    return {"live": True, "user": d["user"]["username"], "title": ls["session_title"], 
                            "url": f"https://kick.com/{nimi}", "game": ls["categories"][0]["name"] if ls["categories"] else "Kick", 
                            "img": d["user"]["profile_pic"], "color": 0x53fc18}
        except: pass
    return {"live": False}

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.kick_loop.start()

    def cog_unload(self):
        self.kick_loop.cancel()

    @tasks.loop(seconds=60)
    async def kick_loop(self):
        try:
            k_docs = await self.bot.kick_col.find({}).to_list(None)
            nyt_kickissa = {}
            unikit_kick = list(set([d["nimi"] for d in k_docs]))
            
            for knimi in unikit_kick:
                res = await tarkista_kick_api(knimi)
                if res.get("live"): 
                    nyt_kickissa[f"kick-{knimi.lower()}"] = res
                await asyncio.sleep(0.5)

            for guild in self.bot.guilds:
                seurattavat_kick = [f"kick-{d['nimi']}" for d in k_docs if d["guild_id"] == guild.id]
                for key in seurattavat_kick:
                    stream_id = f"{guild.id}-{key}"
                    ilmoitettu = await self.bot.sent_alerts_col.find_one({"stream_key": stream_id})
                    
                    if key in nyt_kickissa:
                        if not ilmoitettu:
                            conf = await self.bot.config_col.find_one({"guild_id": guild.id}) or {}
                            chan = guild.get_channel(conf.get("channel_id"))
                            if not chan: continue
                            
                            info = nyt_kickissa[key]
                            emb = discord.Embed(title=info["title"], url=info["url"], color=info["color"])
                            emb.set_author(name=f"{info['user']} on livenä!")
                            emb.add_field(name="Peli", value=info["game"], inline=True)
                            emb.add_field(name="Kesto", value="0min", inline=True)
                            if info.get("img"): emb.set_image(url=info["img"])
                            
                            p_id = conf.get('ping_role_id')
                            msg = await chan.send(content=f"<@&{p_id}>" if p_id else "", embed=emb)
                            await self.bot.sent_alerts_col.update_one({"stream_key": stream_id}, {"$set": {"msg_id": msg.id, "aloitusaika": time.time(), "channel_id": chan.id}}, upsert=True)
                    
                    elif ilmoitettu: # Kick-striimi meni offline
                        kesto = laske_kesto(ilmoitettu.get("aloitusaika"))
                        try:
                            chan = guild.get_channel(ilmoitettu.get("channel_id"))
                            if chan:
                                v = await chan.fetch_message(ilmoitettu["msg_id"])
                                e = v.embeds[0]
                                e.color = discord.Color.dark_grey()
                                e.set_image(url=None)
                                e.set_author(name=f"{e.author.name.split(' on ')[0]} - Loppu.")
                                await v.edit(content=f"🏁 *Striimi päättyi. Kesto: {kesto}*", embed=e)
                        except Exception: 
                            pass
                        await self.bot.sent_alerts_col.delete_one({"stream_key": stream_id})
        except Exception as e:
            logger.error(f"Virhe kick_loopissa: {e}")

    @kick_loop.before_loop
    async def before_kick_loop(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="kick_lisaa", description="Lisää yksi Kick-kanava seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def kick_lisaa(self, interaction: discord.Interaction, nimi: str):
        await self.bot.kick_col.update_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()}, {"$set": {"nimi": nimi.lower(), "guild_id": interaction.guild.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Kick lisätty: {nimi}")

async def setup(bot):
    await bot.add_cog(Kick(bot))