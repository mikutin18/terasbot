import discord
from discord.ext import commands
from discord import app_commands
import sys
import os
import asyncio
import time

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin virallinen ohjekirja")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot Ohjekirja", color=0x2d55ff)
        embed.add_field(name="⚙️ Admin", value="`/aseta_jasenrooli`, `/aseta_striimaajarooli`, `/aseta_tervetuloa`, `/aseta_ehdotuskanava`, `/aseta_kysymyskanava`, `/massaroolitus`, `/testaa_tietokanta`", inline=False)
        embed.add_field(name="🛡️ Mod", value="`/tyhjenna`, `/jaahy`, `/potki`, `/banni` (Tulossa muista moduuleista)", inline=False)
        embed.add_field(name="💡 Yhteisö", value="`/ehdota`, `/kysy_nyt`, `/tikettipaneeli` (Tulossa muista moduuleista)", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="synkkaa", description="🔄 Päivitä kaikki komennot manuaalisesti")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            synced = await self.bot.tree.sync()
            await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

    @app_commands.command(name="aseta_tervetuloa", description="👋 Valitse kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"welcome_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_ehdotuskanava", description="💡 Valitse kanava ehdotuksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_suggest(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"suggest_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ehdotukset ohjattu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_kysymyskanava", description="❓ Valitse kanava päivän kysymyksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_question(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"question_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Päivän kysymykset ohjattu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_jasenrooli", description="✨ Valitse rooli jonka uudet jäsenet saavat")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_member_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"member_role_id": rooli.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**", ephemeral=True)

    @app_commands.command(name="aseta_striimaajarooli", description="🎥 Valitse rooli striimaajille (seurantaan)")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_streamer_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"streamer_role_id": rooli.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**", ephemeral=True)

    @app_commands.command(name="massaroolitus", description="👥 Anna jäsenrooli kaikille joilla sitä ei vielä ole")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_role(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        role_id = conf.get("member_role_id") if conf else None
        
        if not role_id:
            return await interaction.followup.send("❌ Jäsenroolia ei ole asetettu!")

        rooli = interaction.guild.get_role(role_id)
        laskuri = 0
        for member in interaction.guild.members:
            if rooli not in member.roles and not member.bot:
                try:
                    await member.add_roles(rooli)
                    laskuri += 1
                except:
                    continue
        
        await interaction.followup.send(f"✅ Massaroolitus valmis! Rooli annettu {laskuri} jäsenelle.")

    @app_commands.command(name="testaa_tietokanta", description="🗄️ Tarkista yhteys tietokantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_db(self, interaction: discord.Interaction):
        try:
            await self.bot.db_client.admin.command('ping')
            await interaction.response.send_message("✅ Tietokantayhteys on kunnossa!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Tietokantavirhe: {e}", ephemeral=True)

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 TeräsBot käynnistyy uudelleen...", ephemeral=True)
        await asyncio.sleep(1)
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Admin(bot))
