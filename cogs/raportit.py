import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import calendar

class Raportit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.viikkoraportti_loop.start()

    def cog_unload(self):
        self.viikkoraportti_loop.cancel()

    @tasks.loop(hours=24)
    async def viikkoraportti_loop(self):
        """Tarkistaa kerran päivässä, onko sunnuntai-ilta raporttia varten."""
        await self.bot.wait_until_ready()
        
        now = datetime.datetime.now()
        # 6 = Sunnuntai, kello 21:00
        if now.weekday() == 6 and now.hour == 21:
            await self.laheta_viikkoraportti()

    async def laheta_viikkoraportti(self):
        if self.bot.config_col is None: return

        # Haetaan kaikki palvelimet, joilla raportit ovat päällä
        cursor = self.bot.config_col.find({"report_channel": {"$exists": True}})
        async for config in cursor:
            guild = self.bot.get_guild(config["guild_id"])
            if not guild: continue

            kanava = guild.get_channel(int(config["report_channel"]))
            if not kanava: continue

            # Kerätään tilastot (tässä esimerkkinä yksinkertainen kooste)
            # Voit laajentaa tätä hakemalla tietoja lokitietokannasta jos tallennat niitä
            
            embed = discord.Embed(
                title=f"📊 Viikkoraportti: {guild.name}",
                description=f"Tässä on yhteenveto palvelimen tapahtumista viimeisen 7 päivän ajalta.",
                color=0x3498db,
                timestamp=discord.utils.utcnow()
            )

            # Esimerkkitilastoja (näitä voidaan laajentaa kun lokit tallennetaan DB:hen)
            embed.add_field(name="👥 Jäsenmäärä", value=f"{guild.member_count} jäsentä", inline=True)
            embed.add_field(name="🛡️ Turvallisuus", value="Kaikki järjestelmät toiminnassa", inline=True)
            
            # Katsotaan kuinka monta boostia palvelimella on
            embed.add_field(name="✨ Boostit", value=f"Taso {guild.premium_tier} ({guild.premium_subscription_count} boostia)", inline=False)

            embed.set_thumbnail(url=guild.icon.url if guild.icon else None)
            embed.set_footer(text="TeräsBot AI • Automaattinen analyysi")

            try:
                await kanava.send(embed=embed)
            except:
                continue

    @app_commands.command(name="aseta_raportit", description="📍 Aseta kanava viikoittaisille ylläpitoraporteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_reports(self, it: discord.Interaction, kanava: discord.TextChannel):
        if self.bot.config_col is not None:
            await self.bot.config_col.update_one(
                {"guild_id": it.guild.id},
                {"$set": {"report_channel": kanava.id}},
                upsert=True
            )
            await it.response.send_message(f"✅ Viikkoraportit lähetetään kanavalle {kanava.mention} joka sunnuntai klo 21!", ephemeral=True)
        else:
            await it.response.send_message("❌ Tietokantavirhe.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Raportit(bot))
