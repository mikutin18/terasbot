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
        """Listaa kaikki botin 33 komentoa kategorioittain."""
        embed = discord.Embed(
            title="🤖 TeräsBot Ohjekirja", 
            description="Tässä on listaus kaikista saatavilla olevista komennoista.",
            color=0x2d55ff
        )
        
        embed.add_field(name="⚙️ Admin & Asetukset", 
            value="`/synkkaa`, `/aseta_tervetuloa`, `/aseta_ehdotuskanava`, `/aseta_jasenrooli`, `/massaroolitus`, `/testaa_tietokanta`, `/restart`", inline=False)
        
        embed.add_field(name="🛡️ Moderointi", 
            value="`/tyhjenna`, `/jaahy`, `/potki`, `/banni`, `/unban` (ID:llä)", inline=False)
        
        embed.add_field(name="🎥 Striimit (Twitch & Kick)", 
            value="`/twitch_lisaa`, `/twitch_poista`, `/twitch_lista`, `/massatwitch`, `/kick_lisaa`, `/kick_poista`, `/kick_lista`", inline=False)
        
        embed.add_field(name="📩 Tiketit & Yhteisö", 
            value="`/tikettipaneeli`, `/sulje_tiketti`, `/ehdota`, `/kysy_nyt`, `/kysely` (Kultainen äänestys)", inline=False)
        
        embed.add_field(name="🎨 Viihde & Infolaitteet", 
            value="`/vankila`, `/wanted`, `/kayttaja_info`, `/palvelin_info`, `/testaa_tervehdys`", inline=False)

        embed.set_footer(text=f"Yhteensä 33 komentoa | Admin-oikeudet vaaditaan asetuksiin.")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="massatwitch", description="💜 Lisää kaikki tietyn roolin omaavat Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_twitch(self, interaction: discord.Interaction, rooli: discord.Role):
        """Käy läpi roolin jäsenet ja lisää heidät tietokantaan Twitch-seurantaan."""
        await interaction.response.defer(ephemeral=True)
        
        lisatyt = 0
        jo_seurannassa = 0
        
        # Haetaan Twitch-kokoelma botin tietokannasta
        twitch_col = self.bot.db["twitch_users"]

        for jasen in rooli.members:
            if jasen.bot:
                continue
            
            # Puhdistetaan nimi (Discord-nimi -> Twitch-käyttäjänimi oletus)
            twitch_nimi = jasen.display_name.lower().replace(" ", "")

            exists = await twitch_col.find_one({"guild_id": interaction.guild.id, "twitch_name": twitch_nimi})
            
            if not exists:
                await twitch_col.insert_one({
                    "guild_id": interaction.guild.id,
                    "twitch_name": twitch_nimi,
                    "last_status": "offline"
                })
                lisatyt += 1
            else:
                jo_seurannassa += 1

        await interaction.followup.send(
            f"✅ **Massalisäys valmis!**\n"
            f"➕ Lisätty: {lisatyt}\n"
            f"⏭️ Ohitettu: {jo_seurannassa}\n"
            f"*Huom: Komento olettaa, että Discord-nimi vastaa Twitch-nimeä.*"
        )

    # --- JÄRJESTELMÄKOMENNOT ---

    @app_commands.command(name="synkkaa", description="🔄 Päivitä kaikki komennot manuaalisesti Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa globaalisti!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe synkronoinnissa: {e}")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 TeräsBot käynnistyy uudelleen...", ephemeral=True)
        await asyncio.sleep(1)
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
