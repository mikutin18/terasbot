import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import os
from datetime import datetime

class Kick(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.session = aiohttp.ClientSession()
        self.live_tilat = {}
        self.tarkista_kick.start()

    def cog_unload(self):
        self.tarkista_kick.cancel()

    async def hae_seurattavat(self, guild_id):
        # Haetaan seurattavat kyseiselle palvelimelle tietokannasta
        doc = await self.bot.config_col.find_one({"guild_id": guild_id})
        return doc.get("kick_channels", []) if doc else []

    async def hae_kick_tiedot(self, kayttaja):
        url = f"https://kick.com/api/v1/channels/{kayttaja.lower()}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        }
        try:
            async with self.session.get(url, headers=headers) as resp:
                if resp.status == 200:
                    return await resp.json()
                return None
        except Exception:
            return None

    @tasks.loop(minutes=1)
    async def tarkista_kick(self):
        # Käydään läpi kaikki palvelimet, joilla on asetukset
        async for guild_config in self.bot.config_col.find({"kick_channels": {"$exists": True}}):
            guild_id = guild_config["guild_id"]
            for kayttaja in guild_config.get("kick_channels", []):
                tiedot = await self.hae_kick_tiedot(kayttaja)
                if not tiedot: continue

                on_livenä = tiedot.get("livestream") is not None
                tila_avain = f"{guild_id}_{kayttaja}"
                
                if on_livenä and not self.live_tilat.get(tila_avain, False):
                    self.live_tilat[tila_avain] = True
                    await self.laheta_ilmoitus(tiedot, guild_id)
                elif not on_livenä and self.live_tilat.get(tila_avain, False):
                    self.live_tilat[tila_avain] = False

    async def laheta_ilmoitus(self, tiedot, guild_id):
        kayttaja = tiedot['user']['username']
        otsikko = tiedot['livestream']['session_title']
        peli = tiedot['recent_categories'][0]['name'] if tiedot['recent_categories'] else "Ei kategoriaa"
        kuva = tiedot['livestream']['thumbnail']['url']

        config = await self.bot.config_col.find_one({"guild_id": guild_id})
        if not config or "twitch_channel_id" not in config: return

        kanava = self.bot.get_channel(int(config["twitch_channel_id"]))
        if kanava:
            embed = discord.Embed(
                title=f"💚 {kayttaja} on nyt LIVENÄ KICKISSÄ!",
                description=f"**{otsikko}**\n\nPeli: {peli}",
                url=f"https://kick.com/{kayttaja}",
                color=0x53fc18,
                timestamp=datetime.utcnow()
            )
            embed.set_image(url=kuva)
            await kanava.send(content=f"@everyone {kayttaja} aloitti Kick-striimin!", embed=embed)

    @app_commands.command(name="kick_lisaa", description="💚 Lisää Kick-käyttäjä seurantaan")
    async def kick_add(self, interaction: discord.Interaction, nimi: str):
        nimi = nimi.lower()
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"kick_channels": nimi}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ **{nimi}** lisätty Kick-seurantaan!")

    @app_commands.command(name="kick_poista", description="🗑️ Poista Kick-käyttäjä seurannasta")
    async def kick_remove(self, interaction: discord.Interaction, nimi: str):
        nimi = nimi.lower()
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$pull": {"kick_channels": nimi}}
        )
        await interaction.response.send_message(f"🗑️ **{nimi}** poistettu seurannasta.")

    @app_commands.command(name="kick_lista", description="📜 Näytä kaikki seurattavat Kick-käyttäjät")
    async def kick_list(self, interaction: discord.Interaction):
        seurattavat = await self.hae_seurattavat(interaction.guild.id)
        if not seurattavat:
            return await interaction.response.send_message("Lista on tyhjä.")
        await interaction.response.send_message(f"Seurattavat Kick-kanavat: {', '.join(seurattavat)}")

    # MAAGINEN 44. KOMENTO
    @app_commands.command(name="kick_tyhjenna", description="🗑️ Tyhjennä koko Kick-seurantalista")
    @app_commands.checks.has_permissions(administrator=True)
    async def kick_clear(self, interaction: discord.Interaction):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"kick_channels": []}}
        )
        await interaction.response.send_message("✅ Kick-seurantalista on nyt tyhjennetty!")

async def setup(bot):
    await bot.add_cog(Kick(bot))
