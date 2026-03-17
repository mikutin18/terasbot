import discord
from discord.ext import commands, tasks
import datetime

class Raportit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.viikkoraportti_loop.start()

    def cog_unload(self):
        self.viikkoraportti_loop.cancel()

    @tasks.loop(minutes=30)
    async def viikkoraportti_loop(self):
        """Tarkistaa kerran päivässä, onko sunnuntai-ilta."""
        await self.bot.wait_until_ready()
        now = datetime.datetime.now()
        # Sunnuntai klo 21:00 - 21:30 välillä suoritetaan
        if now.weekday() == 6 and now.hour == 21 and now.minute < 31:
            await self.laheta_viikkoraportti()

    async def laheta_viikkoraportti(self):
        if not hasattr(self.bot, 'config_col'): return

        cursor = self.bot.config_col.find({"report_channel": {"$exists": True}})
        async for config in cursor:
            guild = self.bot.get_guild(config["guild_id"])
            if not guild: continue

            kanava = guild.get_channel(int(config["report_channel"]))
            if not kanava: continue

            embed = discord.Embed(
                title=f"📊 Viikkoraportti: {guild.name}",
                description="Yhteenveto palvelimen tilasta viimeiseltä 7 päivältä.",
                color=0x3498db,
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="👥 Jäsenmäärä", value=f"{guild.member_count}", inline=True)
            embed.add_field(name="✨ Boostit", value=f"Taso {guild.premium_tier} ({guild.premium_subscription_count} kpl)", inline=True)
            embed.set_thumbnail(url=guild.icon.url if guild.icon else None)
            embed.set_footer(text="TeräsBot AI Analyysi")

            try:
                await kanava.send(embed=embed)
            except discord.Forbidden:
                continue

async def setup(bot):
    await bot.add_cog(Raportit(bot))
