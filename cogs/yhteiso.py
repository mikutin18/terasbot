import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import os
import aiohttp

# --- MODAL: RAPORTTILOMAKE ---
class RaporttiModal(discord.ui.Modal, title="🚨 Lähetä raportti ylläpidolle"):
    asia = discord.ui.TextInput(
        label="Mitä haluat raportoida?",
        style=discord.TextStyle.long,
        placeholder="Kuvaile tapahtuma, sääntörikkomus tai tekninen ongelma mahdollisimman tarkasti...",
        required=True,
        min_length=10,
        max_length=1000
    )

    def __init__(self, bot, log_channel):
        super().__init__()
        self.bot = bot
        self.log_channel = log_channel

    async def hae_ai_prioriteetti(self, teksti):
        """Käyttää Groqia arvioimaan raportin kiireellisyyden."""
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return "Ei AI-analyysia (API-avain puuttuu)."

        prompt = (f"Analysoi seuraava Discord-palvelimen ylläpitoraportti: '{teksti}'. "
                  "Anna kiireellisyysarvio 1-5 (1=matala, 5=kriittinen) ja lyhyt perustelu. Max 2 lausetta.")
        
        headers = {"Authorization": f"Bearer {api_key.strip()}", "Content-Type": "application/json"}
        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.5
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content'].strip()
        except:
            pass
        return "AI-analyysi ei onnistunut."

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        raportti_teksti = self.asia.value
        ai_arvio = await self.hae_ai_prioriteetti(raportti_teksti)

        embed = discord.Embed(
            title="🚨 Uusi ylläpitoraportti",
            description=f"**Kuvaus:**\n{raportti_teksti}",
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow()
        )
        
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.add_field(name="Lähettäjä", value=f"{interaction.user.mention}\nID: `{interaction.user.id}`", inline=True)
        embed.add_field(name="Kanava", value=interaction.channel.mention if interaction.channel else "Yksityisviesti", inline=True)
        embed.add_field(name="🤖 AI-arvio & Prioriteetti", value=ai_arvio, inline=False)
        embed.set_footer(text="TeräsBot — Valvontajärjestelmä")

        try:
            await self.log_channel.send(embed=embed)
            await interaction.followup.send("✅ Kiitos! Raporttisi on vastaanotettu ja ylläpito käsittelee sen pian.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe raportin välittämisessä: {e}", ephemeral=True)

# --- COG: YHTEISÖKOMENNOT ---
class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="aseta_raportit", description="⚙️ Valitse kanava, jonne raportit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_raportit(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"report_log_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Raportointijärjestelmä aktivoitu kanavalle {kanava.mention}.", ephemeral=True)

    @app_commands.command(name="raportoi", description="Ilmoita sääntörikkomuksesta tai ongelmasta ylläpidolle")
    async def raportoi(self, interaction: discord.Interaction):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        log_id = config.get("report_log_channel") if config else None
        
        if not log_id:
            return await interaction.response.send_message("❌ Raportointikanavaa ei ole asetettu.", ephemeral=True)

        channel = interaction.guild.get_channel(int(log_id))
        if not channel:
            return await interaction.response.send_message("❌ Lokikanavaa ei löydy.", ephemeral=True)

        await interaction.response.send_modal(RaporttiModal(self.bot, channel))

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
