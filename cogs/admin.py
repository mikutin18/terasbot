import discord
from discord import app_commands
from discord.ext import commands
import os
import psutil
import datetime
import asyncio

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002

    # --- BROADCAST ---
    @app_commands.command(name="broadcast", description="📢 Lähetä viesti kaikille palvelimille (Vain omistaja)")
    @app_commands.describe(viesti="Viesti, joka lähetetään kaikille palvelimille")
    async def broadcast(self, interaction: discord.Interaction, viesti: str):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Vain pääkehittäjä voi lähettää yleistiedotteita.", ephemeral=True)

        await interaction.response.defer(ephemeral=True)
        
        onnistuneet = 0
        virheet = 0

        embed = discord.Embed(
            title="📢 TeräsBot Tiedote",
            description=viesti,
            color=0x00ffcc,
            timestamp=discord.utils.utcnow()
        )
        embed.set_footer(text="Tämä on automaattinen järjestelmätiedote.")
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        for guild in self.bot.guilds:
            target_channel = None
            
            # Etsitään sopiva kanava lähetykseen
            if guild.system_channel and guild.system_channel.permissions_for(guild.me).send_messages:
                target_channel = guild.system_channel
            else:
                for channel in guild.text_channels:
                    if channel.permissions_for(guild.me).send_messages:
                        target_channel = channel
                        break
            
            if target_channel:
                try:
                    await target_channel.send(embed=embed)
                    onnistuneet += 1
                    await asyncio.sleep(0.5) # Estetään Rate Limit
                except:
                    virheet += 1
            else:
                virheet += 1

        await interaction.followup.send(f"✅ Tiedote lähetetty!\n- Onnistui: `{onnistuneet}` palvelinta\n- Epäonnistui: `{virheet}` palvelinta")

    # --- DIAGNOSTIIKKA ---
    @app_commands.command(name="stats", description="📊 TeräsBot Pro Diagnostiikka")
    async def stats(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Vain Teräsmies voi katsoa näitä tietoja.", ephemeral=True)

        await interaction.response.defer(ephemeral=True)
        
        process = psutil.Process(os.getpid())
        muisti_kaytto = process.memory_info().rss / 1024 / 1024
        
        # Haetaan uptime turvallisesti
        uptime_dt = getattr(self.bot, 'start_time', datetime.datetime.now())
        uptime = datetime.datetime.now() - uptime_dt
        
        # Haetaan käytössä oleva AI-malli
        ai_malli = getattr(self.bot, 'ai_malli', 'Ei määritetty')
        
        embed = discord.Embed(
            title="🚀 TeräsBot Pro — Järjestelmäraportti", 
            color=0x00ffcc,
            timestamp=discord.utils.utcnow()
        )
        
        embed.add_field(name="Käyttöympäristö", value=f"✅ **Railway Pro**", inline=True)
        embed.add_field(name="Viive (Ping)", value=f"📡 {round(self.bot.latency * 1000)}ms", inline=True)
        embed.add_field(name="Uptime", value=f"⏱️ {str(uptime).split('.')[0]}", inline=True)
        
        embed.add_field(name="AI-Malli", value=f"🧠 `{ai_malli}`", inline=False)
        
        embed.add_field(name="Muistinkäyttö", value=f"💾 {muisti_kaytto:.2f} MB", inline=True)
        embed.add_field(name="Säikeet", value=f"🧵 {process.num_threads()}", inline=True)
        embed.add_field(name="Palvelimet", value=f"🏰 {len(self.bot.guilds)}", inline=True)
        
        embed.set_footer(text="Diagnostiikka päivitetty Pro-tasolle (v2.9.0)")
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="db_check", description="💾 Tietokannan vasteaika")
    async def db_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        if self.bot.config_col is None:
            return await interaction.response.send_message("❌ Tietokanta ei ole yhdistetty.", ephemeral=True)
        
        start = datetime.datetime.now()
        # Tehdään kevyt haku tietokantaan
        await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        end = datetime.datetime.now()
        kesto = (end - start).total_seconds() * 1000
        
        await interaction.response.send_message(f"💾 **Tietokannan vasteaika:** `{kesto:.2f}ms`", ephemeral=True)

    @app_commands.command(name="servulista", description="📜 Listaa palvelimet (Vain omistaja)")
    async def servulista(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        lista = "\n".join([f"- {g.name} ({g.id}) | Jäseniä: {g.member_count}" for g in self.bot.guilds])
        
        # Jos lista on liian pitkä Discordiin (max 2000 merkkiä)
        if len(lista) > 1900:
            lista = lista[:1900] + "\n...ja muita."
            
        await interaction.response.send_message(f"**Palvelimet, joilla olen:**\n{lista}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
