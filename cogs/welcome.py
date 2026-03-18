import discord
from discord.ext import commands
from discord import app_commands

class DynamicRoleView(discord.ui.View):
    """Näkymä, joka pitää napit toiminnassa."""
    def __init__(self, roles_data):
        super().__init__(timeout=None)
        for role_name, role_id in roles_data.items():
            self.add_item(RoleButton(role_name, role_id))

class RoleButton(discord.ui.Button):
    """Yksittäinen nappi roolille."""
    def __init__(self, role_name, role_id):
        super().__init__(
            label=f"Ota {role_name}",
            style=discord.ButtonStyle.primary,
            custom_id=f"role_{role_id}"
        )
        self.role_id = int(role_id)

    async def callback(self, interaction: discord.Interaction):
        role = interaction.guild.get_role(self.role_id)
        if not role:
            return await interaction.response.send_message("❌ Roolia ei löydy.", ephemeral=True)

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
        """Tämä aktivoituu kun joku liittyy palvelimelle."""
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if not config or "tervetuloa_kanava" not in config:
            return

        channel = self.bot.get_channel(config["tervetuloa_kanava"])
        if not channel:
            return

        # AI-tervehdys
        tervehdys = f"Tervehdys {member.mention}! Mukava saada sinut mukaan yhteisöön."
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = f"Keksi todella lyhyt ja ystävällinen tervetuloviesti käyttäjälle {member.name} palvelimelle {member.guild.name}. Mainitse että roolit voi ottaa alta."
                res = self.bot.ai.models.generate_content(model=self.bot.ai_malli, contents=prompt)
                tervehdys = res.text
            except:
                pass

        roles_data = config.get("tervetuloa_roolit", {})
        view = DynamicRoleView(roles_data) if roles_data else None

        embed = discord.Embed(title=f"👋 Tervetuloa, {member.name}!", description=tervehdys, color=0x2ecc71)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"Jäsen nro: {member.guild.member_count}")
        
        await channel.send(content=member.mention, embed=embed, view=view)

    # --- HALLINTAKOMENNOT ---

    @app_commands.command(name="aseta_tervetuloa_kanava", description="Valitse kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"tervetuloa_kanava": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetuloviestit lähetetään jatkossa kanavalle {kanava.mention}", ephemeral=True)

    @app_commands.command(name="lisaa_tervetuloa_rooli", description="Lisää roolinappi tervetuloviestiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_role(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {f"tervetuloa_roolit.{rooli.name}": rooli.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Rooli **{rooli.name}** lisätty tervetulonappeihin.", ephemeral=True)

    @app_commands.command(name="poista_tervetuloa_rooli", description="Poista roolinappi")
    @app_commands.checks.has_permissions(administrator=True)
    async def remove_role(self, interaction: discord.Interaction, roolin_nimi: str):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$unset": {f"tervetuloa_roolit.{roolin_nimi}": ""}}
        )
        await interaction.response.send_message(f"🗑️ Rooli **{roolin_nimi}** poistettu napeista.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
