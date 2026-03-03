import discord
from discord.ext import commands
from discord import app_commands
import sys
import os
import asyncio

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin virallinen ohjekirja")
    async def ohje(self, interaction: discord.Interaction):
        """Listaa kaikki botin komennot kategorioittain."""
        embed = discord.Embed(
            title="🤖 TeräsBot Ohjekirja", 
            description="Tässä on listaus kaikista saatavilla olevista komennoista.",
            color=0x2d55ff
        )
        
        embed.add_field(name="⚙️ Admin & Asetukset", 
            value="`/synkkaa`, `/restart`, `/massatwitch`, `/aseta_tervetuloa`, `/aseta_ehdotuskanava`, `/aseta_twitchkanava`, `/aseta_kickkanava`, `/aseta_jasenrooli`, `/massaroolitus`, `/testaa_tietokanta`", inline=False)
        
        embed.add_field(name="🛡️ Moderointi", 
            value="`/tyhjenna`, `/jaahy`, `/potki`, `/banni`, `/unban` (ID:llä)", inline=False)
        
        embed.add_field(name="🎥 Striimit (Twitch & Kick)", 
            value="`/twitch_lisaa`, `/twitch_poista`, `/twitch_lista`, `/kick_lisaa`, `/kick_poista`, `/kick_lista`", inline=False)
        
        embed.add_field(name="📩 Tiketit & Yhteisö", 
            value="`/tikettipaneeli`, `/sulje_tiketti`, `/ehdota`, `/kysy_nyt`, `/kysely`, `/testaa_tervetuloa`", inline=False)
        
        embed.add_field(name="🎨 Viihde & Infolaitteet", 
            value="`/vankila`, `/wanted`, `/kayttaja_info`, `/palvelin_info`, `/testaa_tervehdys`", inline=False)

        embed.set_footer(text="Admin-komennot vaativat järjestelmänvalvojan oikeudet.")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="massatwitch", description="💜 Lisää tietyn roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_twitch(self, interaction: discord.Interaction, rooli: discord.Role):
        """Käy läpi roolin jäsenet ja lisää heidät tietokantaan."""
        await interaction.response.defer(ephemeral=True)
        twitch_col = self.bot.db["twitch_users"]
        lisatyt = 0

        for jasen in rooli.members:
            if not jasen.bot:
                # Puhdistetaan nimi (Discord-nimi -> oletettu Twitch-nimi)
                nimi = jasen.display_name.lower().replace(" ", "")
                exists = await twitch_col.find_one({"guild_id": interaction.guild.id, "twitch_name": nimi})
                if not exists:
                    await twitch_col.insert_one({
                        "guild_id": interaction.guild.id, 
                        "twitch_name
