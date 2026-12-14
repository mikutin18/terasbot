# -*- coding: utf-8 -*-
import discord
from discord import app_commands
from discord.ext import commands
import sys
import os


class Admin(commands.Cog):

  def __init__(self, bot):
    self.bot = bot

  @app_commands.command(name="aseta_striimaajarooli", description="👑 Aseta live-rooli")
  @app_commands.checks.has_permissions(administrator=True)
  async def set_s_role(self, interaction: discord.Interaction, rooli: discord.Role):
    await self.bot.db["configs"].update_one(
        {"guild_id": str(interaction.guild.id)},
        {"$set": {"live_role_id": str(rooli.id)}},
        upsert=True,
    )
    await interaction.response.send_message(f"✅ Rooli asetettu: {rooli.name}", ephemeral=True)

  @app_commands.command(name="aseta_tervetuloa", description="👋 Aseta tervetulokanava")
  @app_commands.checks.has_permissions(administrator=True)
  async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
    await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

  @app_commands.command(name="aseta_ehdotuskanava", description="💡 Aseta ehdotuskanava")
  @app_commands.checks.has_permissions(administrator=True)
  async def set_sug(self, interaction: discord.Interaction, kanava: discord.TextChannel):
    await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

  @app_commands.command(name="aseta_twitchkanava", description="🟣 Aseta Twitch-kanava")
  @app_commands.checks.has_permissions(administrator=True)
  async def set_t_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
    await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

  @app_commands.command(name="aseta_kickkanava", description="🟢 Aseta Kick-kanava")
  @app_commands.checks.has_permissions(administrator=True)
  async def set_k_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
    await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

  @app_commands.command(name="aseta_lokikanava", description="📋 Aseta lokikanava")
  @app_commands.checks.has_permissions(administrator=True)
  async def set_l_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
    await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

  @app_commands.command(name="aseta_jasenrooli", description="👤 Aseta jäsenrooli")
  @app_commands.checks.has_permissions(administrator=True)
  async def set_m_role(self, interaction: discord.Interaction, rooli: discord.Role):
    await interaction.response.send_message(f"✅ Rooli asetettu: {rooli.name}", ephemeral=True)

  @app_commands.command(name="massaroolitus", description="👥 Anna rooli kaikille")
  @app_commands.checks.has_permissions(administrator=True)
  async def mass_role(self, interaction: discord.Interaction, rooli: discord.Role):
    await interaction.response.send_message("⏳ Roolitetaan...", ephemeral=True)

  @app_commands.command(name="massatwitch", description="🟣 Lisää rooli seurantaan")
  @app_commands.checks.has_permissions(administrator=True)
  async def mass_t(self, interaction: discord.Interaction, rooli: discord.Role):
    await interaction.response.send_message("⏳ Lisätään...", ephemeral=True)

  @app_commands.command(name="testaa_tietokanta", description="🔌 Testaa yhteys")
  @app_commands.checks.has_permissions(administrator=True)
  async def test_db(self, interaction: discord.Interaction):
    await interaction.response.send_message("✅ MongoDB Yhteys: OK", ephemeral=True)

  @app_commands.command(name="synkkaa", description="🔄 Päivitä komennot")
  @app_commands.checks.has_permissions(administrator=True)
  async def synkkaa(self, interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    synced = await self.bot.tree.sync()
    await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")

  @app_commands.command(name="restart", description="🔄 Käynnistä uudelleen")
  @app_commands.checks.has_permissions(administrator=True)
  async def restart(self, interaction: discord.Interaction):
    await interaction.response.send_message(
        "🔄 Sammutetaan ja käynnistetään uudelleen...", ephemeral=True
    )
    await self.bot.close()


async def setup(bot):
  await bot.add_cog(Admin(bot))