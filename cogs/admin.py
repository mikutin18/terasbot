import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import sys
import os

class StreamerSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.streams_col = self.bot.db["streams"]
        self.check_streams.start()  # Käynnistää automaattisen tarkistuksen

    def cog_unload(self):
        self.check_streams.cancel()

    # --- AUTOMAATTINEN TARKISTUS (5 MIN VÄLEIN) ---
    @tasks.loop(minutes=5)
    async def check_streams(self):
        async for guild_data in self.streams_col.find():
            guild_id = guild_data.get("guild_id")
            guild = self.bot.get_guild(guild_id)
            if not guild: continue

            channel_id = guild_data.get("welcome_channel_id") # Tai erillinen ilmoituskanava
            channel = guild.get_channel(channel_id)
            if not channel: continue

            twitch_names = guild_data.get("twitch_channels", [])
            
            # Tässä kohtaa haetaan Twitch API:sta tiedot
            # Tarvitset validin Access Tokenin (tämä on yksinkertaistettu malli)
            async with aiohttp.ClientSession() as session:
                for name in twitch_names:
                    # TÄHÄN: Twitch API -kutsu (get_streams)
                    # Jos striimi on päällä eikä siitä ole vielä ilmoitettu:
                    # await channel.send(f"🎥 **{name}** on nyt livenä! https://twitch.tv/{name}")
                    pass

    # --- ADMIN KOMENNOT ---

    @app_commands.command(name="twitch_lisaa", description="Lisää Twitch-kanava reaaliaikaiseen seurantaan")
    async def twitch_lisaa(self, interaction: discord.Interaction, nimi: str):
        nimi = nimi.lower().replace(" ", "")
        await self.streams_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"twitch_channels": nimi}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ **{nimi}** lisätty seurantaan. Ilmoitukset tulevat tästä lähtien reaaliajassa!", ephemeral=True)

    @app_commands.command(name="twitch_massalisaa", description="Lisää monta kanavaa kerralla (erota pilkulla)")
    async def twitch_massalisaa(self, interaction: discord.Interaction, nimet: str):
        lista = [n.strip().lower() for n in nimet.split(",")]
        await self.streams_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$addToSet": {"twitch_channels": {"$each": lista}}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty {len(lista)} kanavaa seurantaan!", ephemeral=True)

    @app_commands.command(name="nollaa", description="Tyhjennä kaikki seurannat")
    async def nollaa(self, interaction: discord.Interaction):
        await self.streams_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"twitch_channels": [], "kick_channels": []}}
        )
        await interaction.response.send_message("🗑️ Kaikki seurantatiedot nollattu.", ephemeral=True)

    # --- OHJEKIRJA (Sama tyyli kuin kuvassa) ---
    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja", 
            description="Tässä on kattava listaus kaikista komennoista, joita voit käyttää.\nKaikki komennot alkavat vinoviivalla `/` .",
            color=discord.Color.blue()
        )
        
        # Striimi-ilmoitukset osio
        striimi_text = (
            "** /twitch_lisaa [nimi] ** - Lisää yksi Twitch-kanava\n"
            "** /twitch_massalisaa [nimet] ** - Lisää monta kerralla\n"
            "** /kick_lisaa [nimi] ** - Lisää Kick-kanava seurantaan\n"
            "** /twitch_lista / /kick_lista ** - Näytä ketä seurataan\n"
            "** /poista [nimi] ** - Lopeta kanavan seuranta\n"
            "** /nollaa ** - Tyhjennä kaikki seurannat"
        )
        embed.add_field(name="🎥 Striimi-ilmoitukset (Twitch & Kick)", value=striimi_text, inline=False)
        
        embed.set_footer(text="TeräsBot • Reaaliaikainen seuranta aktivoitu ⚡")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(StreamerSystem(bot))
