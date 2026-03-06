import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista 44 komennosta")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🦾 TeräsBot - Ohjekirja", 
            description="Botti on nyt konfiguroitu erillisille kanaville! Käytössä on yhteensä **44 komentoa**.",
            color=0x2d55ff
        )
        
        # 🤖 AI & INFO
        embed.add_field(
            name="🤖 Tekoäly & Tieto", 
            value="`@TeräsBot` (Chat), `tiivistä`, `uutiset`, `sää` ", 
            inline=False
        )
        
        # 📺 STRIIMIT (Twitch & Kick)
        embed.add_field(
            name="📺 Striimit (Viiveetön)", 
            value="`twitch_lisaa`, `twitch_lista`, `twitch_tyhjenna`, `kick_lisaa`, `kick_lista`, `kick_poista` ", 
            inline=False
        )
        
        # 🛡️ MODEROINTI
        embed.add_field(
            name="🛡️ Moderointi", 
            value="`vankila`, `wanted`, `tyhjenna`, `jaahy`, `banni`, `unban` ", 
            inline=False
        )
        
        # 🎲 VIIHDE & YHTEISÖ
        embed.add_field(
            name="🎲 Viihde & Yhteisö", 
            value="`ehdota`, `kysy_nyt`, `tunnustus`, `kysely`, `noppa`, `kolikko`, `rakkausmittari`, `läpsäise` ", 
            inline=False
        )
        
        # ⚙️ JÄRJESTELMÄ & KANAVAT
        embed.add_field(
            name="⚙️ Kanavien Hallinta (Admin)", 
            value="`aseta_kysymyskanava`, `aseta_tervetulokanava`, `aseta_lokikanava`, `aseta_twitchkanava`, `synkkaa`, `restart` ", 
            inline=False
        )
        
        # 🎵 MUSIIKKI
        embed.add_field(
            name="🎵 Musiikki", 
            value="`soita`, `pysäytä`, `jono`, `ohita` ", 
            inline=False
        )
        
        embed.set_footer(text="TeräsBot 2026 • Kaikki kanavat eritelty • 44 komentoa")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_kysymyskanava", description="❓ Aseta kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_question(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"question_channel_id": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset asetettu kanavalle {kanava.mention}")

    @app_commands.command(name="aseta_tervetulokanava", description="👋 Aseta kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"welcome_channel_id": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetuloviestit asetettu kanavalle {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava", description="📝 Aseta kanava palvelimen lokeille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_logs(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"log_channel_id": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Palvelimen lokit asetettu kanavalle {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava", description="📺 Aseta kanava striimi-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_twitch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"twitch_channel_id": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Twitch-ilmoitukset asetettu kanavalle {kanava.mention}")

    @app_commands.command(name="synkkaa", description="🔄 Päivitä botin komennot")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync_commands(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ **{len(synced)} komentoa päivitetty!**")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...")
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
