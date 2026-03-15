import discord
from discord import app_commands
from discord.ext import commands
import os
import psutil
import platform
import datetime

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002

    # --- DIAGNOSTIIKKA ---
    @app_commands.command(name="stats", description="📊 TeräsBot Pro Diagnostiikka")
    async def stats(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Vain Teräsmies voi katsoa näitä tietoja.", ephemeral=True)

        await interaction.response.defer(ephemeral=True)
        
        # Haetaan prosessin tiedot
        process = psutil.Process(os.getpid())
        muisti_kaytto = process.memory_info().rss / 1024 / 1024
        uptime = datetime.datetime.now() - self.bot.start_time
        
        embed = discord.Embed(
            title="🚀 TeräsBot Pro — Järjestelmäraportti", 
            color=0x00ffcc,
            timestamp=discord.utils.utcnow()
        )
        
        embed.add_field(name="Käyttöympäristö", value=f"✅ **Render Pro**", inline=True)
        embed.add_field(name="Viive (Ping)", value=f"📡 {round(self.bot.latency * 1000)}ms", inline=True)
        embed.add_field(name="Uptime", value=f"⏱️ {str(uptime).split('.')[0]}", inline=True)
        
        embed.add_field(name="Muistinkäyttö", value=f"💾 {muisti_kaytto:.2f} MB", inline=True)
        embed.add_field(name="Säikeet", value=f"🧵 {process.num_threads()}", inline=True)
        embed.add_field(name="Palvelimet", value=f"🏰 {len(self.bot.guilds)}", inline=True)
        
        embed.add_field(name="Tallennustila", value="📁 5 GB (Persistent)", inline=True)
        embed.add_field(name="Lokihistoria", value="📜 7 Päivää", inline=True)
        embed.add_field(name="Ylläpitäjä", value=f"👑 <@{self.owner_id}>", inline=True)

        embed.set_footer(text="Diagnostiikka päivitetty Pro-tasolle")
        
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="db_check", description="💾 Tietokannan vasteaika")
    async def db_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        start = datetime.datetime.now()
        await self.bot.config_col.find_one({"test": "ping"})
        end = datetime.datetime.now()
        kesto = (end - start).total_seconds() * 1000
        
        await interaction.response.send_message(f"💾 **Tietokanta:** {kesto:.2f}ms", ephemeral=True)

    # --- TIETOKANNAN HALLINTA (LISÄTTY) ---
    @app_commands.command(name="nollaa_tietokanta", description="⚠️ TYHJENNÄ TIETOKANTA (Vain kehittäjälle)")
    @app_commands.describe(kohde="Mitä haluat tyhjentää?")
    @app_commands.choices(kohde=[
        app_commands.Choice(name="Vain tämän palvelimen asetukset", value="guild"),
        app_commands.Choice(name="Vain striimien välimuisti (nollaa jumit)", value="cache"),
        app_commands.Choice(name="KAIKKI TIETO (Koko botti tyhjäksi)", value="all")
    ])
    async def nollaa_db(self, interaction: discord.Interaction, kohde: str):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Sinulla ei ole oikeuksia tähän komentoon.", ephemeral=True)

        await interaction.response.defer(ephemeral=True)

        try:
            if kohde == "guild":
                result = await self.bot.config_col.delete_one({"guild_id": interaction.guild.id})
                msg = f"✅ Palvelimen `{interaction.guild.name}` asetukset pyyhitty."
            elif kohde == "cache":
                await self.bot.config_col.update_many({}, {"$set": {"live_cache": {}}})
                msg = "✅ Striimien välimuistit nollattu kaikilta palvelimilta."
            elif kohde == "all":
                await self.bot.config_col.delete_many({})
                msg = "🚨 **KAIKKI TIETOKANNAN TIEDOT POISTETTU.**"

            await interaction.followup.send(msg)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

async def setup(bot):
    await bot.add_cog(Admin(bot))
