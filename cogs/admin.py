import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot Ohje", color=discord.Color.blue())
        embed.add_field(name="🛡️ Mod", value="`/tyhjenna` • `/jaahy` • `/banni`", inline=False)
        embed.add_field(name="🎥 Striimit", value="`/twitch_lisaa` • `/kick_lisaa` • `/poista`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/massaroolitus`", inline=False)
        embed.add_field(name="🛠️ Ekstrat", value="`/kysely` • `/tikettipaneeli` • `/roolilista`", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_tervetuloa", description="Aseta tervetulokanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="Aseta rooli joka annetaan uusille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"auto_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Automaattinen rooli asetettu: {rooli.name}")

    @app_commands.command(name="massaroolitus", description="Lisää rooli kaikille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        count = 0
        # Varmista että botilla on 'members' intent päällä
        async for member in interaction.guild.fetch_members(limit=None):
            if not member.bot and rooli not in member.roles:
                try:
                    await member.add_roles(rooli)
                    count += 1
                except: continue
        await interaction.followup.send(f"⚡ Roolitettu {count} jäsentä!")

async def setup(bot):
    await bot.add_cog(Admin(bot))
