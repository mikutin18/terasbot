import discord
from discord import app_commands
from discord.ext import commands
import asyncio

class RaporttiModal(discord.ui.Modal, title="🚨 Lähetä raportti ylläpidolle"):
    asia = discord.ui.TextInput(
        label="Mitä haluat raportoida?",
        style=discord.TextStyle.long,
        placeholder="Kuvaile tapahtuma tai ongelma mahdollisimman tarkasti...",
        required=True,
        min_length=10,
        max_length=1000
    )

    def __init__(self, bot, log_channel):
        super().__init__()
        self.bot = bot
        self.log_channel = log_channel

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True) # Estetään timeout
        
        raportti_teksti = self.asia.value
        ai_arvio = "Ei analyysia saatavilla."

        # --- AI-ANALYYSI (Valinnainen) ---
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = (f"Analysoi seuraava ylläpitoraportti: '{raportti_teksti}'. "
                          "Arvioi kiireellisyys asteikolla 1-5 ja anna lyhyt suositus jatkotoimista. Max 2 lausetta.")
                
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None, 
                    lambda: self.bot.ai.models.generate_content(model=self.bot.ai_malli, contents=prompt)
                )
                if response.text:
                    ai_arvio = response.text
            except Exception as e:
                ai_arvio = f"AI-analyysi epäonnistui: {e}"

        # Rakennetaan raportti-embed
        embed = discord.Embed(
            title="🚨 Uusi raportti",
            description=raportti_teksti,
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.add_field(name="Raportoija", value=f"{interaction.user.mention} (ID: `{interaction.user.id}`)", inline=True)
        embed.add_field(name="Kanava", value=interaction.channel.mention if interaction.channel else "Tuntematon", inline=True)
        
        # Lisätään AI-analyysi omaan kenttäänsä
        embed.add_field(name="🤖 AI-analyysi", value=ai_arvio, inline=False)
        
        try:
            await self.log_channel.send(embed=embed)
            await interaction.followup.send("✅ Kiitos! Raporttisi on lähetetty ylläpidon tarkistettavaksi.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe raportin lähetyksessä: {e}", ephemeral=True)

class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="aseta_raportit", description="⚙️ Aseta kanava raportteja varten")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_raportit(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"report_log_channel": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Raportit ohjataan jatkossa kanavalle {kanava.mention}.", ephemeral=True)

    @app_commands.command(name="raportoi", description="Lähetä raportti tai ilmoitus ylläpidolle")
    async def raportoi(self, interaction: discord.Interaction):
        # Haetaan konfiguraatio
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id}) if hasattr(self.bot, 'config_col') else None
        log_id = config.get("report_log_channel") if config else None
        
        if not log_id:
            return await interaction.response.send_message(
                "❌ Raportointikanavaa ei ole asetettu! Ylläpitäjän on käytettävä `/aseta_raportit` ensin.", 
                ephemeral=True
            )

        channel = interaction.guild.get_channel(int(log_id))
        if not channel:
            return await interaction.response.send_message("❌ Asetettua lokikanavaa ei löydy.", ephemeral=True)

        # Avataan Modal-ikkuna
        await interaction.response.send_modal(RaporttiModal(self.bot, channel))

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
