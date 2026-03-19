import discord
from discord.ext import commands, tasks
from discord import app_commands
import datetime

class Raportit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.viimeisin_raportti_pvm = None # Estää tuplalähetykset
        self.viikkoraportti_loop.start()

    def cog_unload(self):
        self.viikkoraportti_loop.cancel()

    @tasks.loop(minutes=15) # Tihennetty tarkistus, jotta kello 21:00 ei jää välistä
    async def viikkoraportti_loop(self):
        """Tarkistaa kerran viikossa, onko sunnuntai-ilta klo 21."""
        await self.bot.wait_until_ready()
        
        nyt = datetime.datetime.now()
        tanaan = nyt.date()

        # Sunnuntai (6), klo 21, ja varmistus ettei tänään ole jo lähetetty
        if nyt.weekday() == 6 and nyt.hour == 21 and self.viimeisin_raportti_pvm != tanaan:
            await self.laheta_viikkoraportti()
            self.viimeisin_raportti_pvm = tanaan

    async def laheta_viikkoraportti(self):
        if not hasattr(self.bot, 'config_col'): return

        # Haetaan kaikki palvelimet, joilla raportointi on päällä
        cursor = self.bot.config_col.find({"report_channel": {"$exists": True}})
        
        async for config in cursor:
            guild_id = int(config["guild_id"])
            guild = self.bot.get_guild(guild_id)
            if not guild: continue

            kanava = guild.get_channel(int(config["report_channel"]))
            if not kanava: continue

            embed = discord.Embed(
                title=f"📊 Viikkoraportti: {guild.name}",
                description="Yhteenveto palvelimen tilasta ja kasvusta.",
                color=0x3498db,
                timestamp=discord.utils.utcnow()
            )
            
            # Tilastotiedot
            embed.add_field(name="👥 Jäsenmäärä", value=f"**{guild.member_count}**", inline=True)
            embed.add_field(name="✨ Boostit", value=f"Taso {guild.premium_tier} ({guild.premium_subscription_count} kpl)", inline=True)
            
            # Lisätietoja (esim. luontipäivä tai roolien määrä)
            embed.add_field(name="🛡️ Roolit", value=f"{len(guild.roles)} kpl", inline=True)
            
            if guild.icon:
                embed.set_thumbnail(url=guild.icon.url)
            
            embed.set_footer(text="TeräsBot AI Analyysi • Raportti generoitu")

            try:
                await kanava.send(embed=embed)
                print(f"✅ Viikkoraportti lähetetty palvelimelle: {guild.name}")
            except discord.Forbidden:
                print(f"❌ Ei oikeuksia lähettää raporttia palvelimelle: {guild.name}")

    # --- ASETUSKOMENTO ---

    @app_commands.command(name="aseta_raportit", description="Aseta kanava viikkoraporteille (Sunnuntaisin klo 21)")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_raportit(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.defer(ephemeral=True)
        
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"report_channel": str(kanava.id)}},
            upsert=True
        )
        
        await interaction.followup.send(f"✅ Viikkoraportit tilattu kanavalle: {kanava.mention}")

async def setup(bot):
    await bot.add_cog(Raportit(bot))
