import discord
from discord import app_commands
from discord.ext import commands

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
        embed = discord.Embed(
            title="🚨 Uusi raportti",
            description=self.asia.value,
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.add_field(name="Raportoija", value=f"{interaction.user.mention} (ID: `{interaction.user.id}`)")
        embed.add_field(name="Kanava", value=interaction.channel.mention if interaction.channel else "Tuntematon")
        
        try:
            await self.log_channel.send(embed=embed)
            await interaction.response.send_message("✅ Kiitos! Raporttisi on lähetetty ylläpidon tarkistettavaksi.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe raportin lähetyksessä: {e}", ephemeral=True)

class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="raportoi", description="Lähetä raportti tai ilmoitus ylläpidolle")
    async def raportoi(self, interaction: discord.Interaction):
        # Haetaan lokikanava
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        log_id = config.get("log_channel") if config else None
        
        if not log_id:
            return await interaction.response.send_message(
                "❌ Lokikanavaa ei ole asetettu! Ylläpitäjän on käytettävä `/aseta_lokit` ensin.", 
                ephemeral=True
            )

        channel = interaction.guild.get_channel(int(log_id))
        if not channel:
            return await interaction.response.send_message("❌ Lokikanavaa ei löydy. Tarkista asetukset.", ephemeral=True)

        # Avataan Modal-ikkuna
        await interaction.response.send_modal(RaporttiModal(self.bot, channel))

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
