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
        if not role: return await interaction.response.send_message("❌ Roolia ei löydy.", ephemeral=True)
        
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

        # AI-kutsu (korjattu SDK-muoto)
        tervehdys = f"Tervetuloa {member.mention}!"
        if self.bot.ai:
            try:
                res = self.bot.ai.models.generate_content(
                    model=self.bot.ai_malli,
                    contents=f"Keksi lyhyt tervetuloviesti käyttäjälle {member.name} palvelimella {member.guild.name}."
                )
                tervehdys = res.text
            except: pass

        roles_data = config.get("tervetuloa_roolit", {})
        view = DynamicRoleView(roles_data) if roles_data else None
        
        embed = discord.Embed(title="Uusi jäsen!", description=tervehdys, color=0x2ecc71)
        embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(content=member.mention, embed=embed, view=view)

    @app_commands.command(name="aseta_tervetuloa_kanava", description="Aseta kanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"tervetuloa_kanava": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Kanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="lisaa_tervetuloa_rooli", description="Lisää roolinappi")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {f"tervetuloa_roolit.{rooli.name}": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Nappi lisätty: {rooli.name}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
