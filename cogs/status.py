import discord
from discord import app_commands
from discord.ext import commands
import time
import asyncio
import math
from groq import AsyncGroq
import os

class Status(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.groq_client = AsyncGroq()

    async def _test_database(self):
        if not hasattr(self.bot, "db") or self.bot.db is None:
            return "❌ Ei tietokantayhteyttä alustettu botissa"
            
        try:
            db_start = time.time()
            await self.bot.db.client.admin.command("ping")
            db_ping = round((time.time() - db_start) * 1000)
            return f"🟢 Yhdistetty (`{db_ping}ms`)"
        except Exception as e:
            return f"❌ Virhe: {str(e)[:50]}"

    async def _test_groq(self):
        if not os.getenv("GROQ_API_KEY"):
            return "❌ API-avain puuttuu järjestelmästä"
            
        try:
            ai_start = time.time()
            await self.groq_client.chat.completions.create(
                messages=[{"role": "user", "content": "ping"}],
                model="openai/gpt-oss-120b",
                max_tokens=1
            )
            ai_ping = round((time.time() - ai_start) * 1000)
            return f"🟢 Yhdistetty (`{ai_ping}ms`)"
        except Exception as e:
            return f"❌ Virhe: {str(e)[:50]}"

    @app_commands.command(name="diagnostiikka", description="Tarkistaa botin ja kaikkien rajapintojen tilan")
    async def diagnostics(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        start_time = time.time()
        
        try:
            latency = self.bot.latency
            if math.isnan(latency) or math.isinf(latency):
                discord_ping = "Ladataan..."
            else:
                discord_ping = f"`{round(latency * 1000)}ms`"
        except Exception:
            discord_ping = "❌ Ei yhteyttä"
        
        results = await asyncio.gather(
            self._test_database(),
            self._test_groq(),
            return_exceptions=True
        )
        
        db_status = results[0] if isinstance(results[0], str) else "❌ Virhe taustatehtävässä"
        ai_status = results[1] if isinstance(results[1], str) else "❌ Virhe taustatehtävässä"

        total_ping = round((time.time() - start_time) * 1000)

        kaikki_ok = "🟢" in ai_status and "🟢" in db_status and "❌" not in discord_ping
        embed_color = discord.Color.green() if kaikki_ok else discord.Color.red()

        embed = discord.Embed(
            title="📊 TeräsBot - Järjestelmän tila",
            color=embed_color,
            timestamp=discord.utils.utcnow()
        )

        embed.add_field(name="📶 Discord Latenssi", value=discord_ping, inline=True)
        embed.add_field(name="⏱️ Kokonaisvasteaika", value=f"`{total_ping}ms`", inline=True)
        embed.add_field(name="-- Tarjotut palvelut --", value="", inline=False)
        embed.add_field(name="🗄️ MongoDB Atlas", value=db_status, inline=False)
        embed.add_field(name="🤖 Groq AI API", value=ai_status, inline=False)
        
        if kaikki_ok:
            embed.set_footer(text="✅ Kaikki järjestelmät toiminnassa!")
        else:
            embed.set_footer(text="⚠️ Joissakin järjestelmissä on häiriöitä!")

        await interaction.followup.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Status(bot))