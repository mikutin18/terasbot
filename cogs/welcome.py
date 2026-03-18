import discord
from discord.ext import commands
from discord import app_commands

class DynamicRoleView(discord.ui.View):
    def __init__(self, roles_data):
        super().__init__(timeout=None)
        for role_name, role_id in roles_data.items():
            self.add_item(RoleButton(role_name, role_id))

class RoleButton(discord.ui.Button):
    def __init__(self, role_name, role_id):
        super().__init__(label=f"Ota {role_name}", style=discord.ButtonStyle.primary, custom_id=f"role_{role_id}")
        self.role_id = int(role_id)

    async def callback(self, interaction: discord.Interaction):
        role = interaction.guild.get_role(self.role_id)
        if not role: 
            return await interaction.response.send_message("❌ Roolia ei löydy palvelimelta.", ephemeral=True)
        
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"✅ Rooli **{role.name}** poistettu.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"✅ Sinulle annettiin rooli **{role.name}**!", ephemeral=True)

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if not config or "tervetuloa_kanava" not in config: return

        channel = self.bot.get_channel(config["tervetuloa_kanava"])
        if not channel: return

        tervehdys = f"Tervetuloa {member.mention}!"
        if self.bot.ai:
            try:
                res = self.bot.ai.models.generate_content(
                    model=self.bot.ai_malli,
                    contents=f"Keksi lyhyt ja mukava tervetuloviesti käyttäjälle {member.name} palvelimella {member.guild.name}."
                )
                tervehdys = res.text
            except: pass

        roles_data = config.get("tervetuloa_roolit", {})
        view = DynamicRoleView(roles_data) if roles_data else None
        
        embed = discord.Embed(title="Uusi jäsen saapui!", description=tervehdys, color=0x2ecc71)
        embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(content=member.mention, embed=embed, view=view)

    @app_commands.command(name="aseta_tervetuloa_kanava", description="Aseta kanava, jonne tervetuloviestit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"tervetuloa_kanava": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="lisaa_tervetuloa_rooli", description="Lisää uusi roolinappi tervetuloviestiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_role(self, interaction: discord.Interaction, rooli: discord.Role):
        # Tallentaa roolin nimen ja ID:n tietokantaan
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {f"tervetuloa_roolit.{rooli.name}": rooli.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Rooli **{rooli.name}** lisätty tervetulonappeihin.", ephemeral=True)

    @app_commands.command(name="poista_tervetuloa_rooli", description="Poista roolinappi tervetuloviestistä")
    @app_commands.checks.has_permissions(administrator=True)
    async def remove_role(self, interaction: discord.Interaction, roolin_nimi: str):
        # Poistaa kentän tietokannasta nimen perusteella
        result = await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$unset": {f"tervetuloa_roolit.{roolin_nimi}": ""}}
        )
        
        if result.modified_count > 0:
            await interaction.response.send_message(f"✅ Nappi **{roolin_nimi}** poistettu.", ephemeral=True)
        else:
            await interaction.response.send_message(f"❌ Nappia nimellä **{roolin_nimi}** ei löytynyt tietokannasta.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
