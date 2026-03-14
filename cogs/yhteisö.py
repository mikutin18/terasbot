import discord
from discord import app_commands
from discord.ext import commands

# --- PYSYVÄT NAPIT (Persistent View) ---
class TervetuloaNapit(discord.ui.View):
    def __init__(self, jasen_id, stream_id):
        super().__init__(timeout=None)
        self.jasen_id = jasen_id
        self.stream_id = stream_id

    @discord.ui.button(label="Ota Jäsen-rooli ✨", style=discord.ButtonStyle.success, custom_id="teras_jasen_btn")
    async def jasen(self, interaction: discord.Interaction, button: discord.ui.Button):
        rooli = interaction.guild.get_role(self.jasen_id)
        if not rooli: return await interaction.response.send_message("❌ Roolia ei löydy!", ephemeral=True)
        
        if rooli in interaction.user.roles:
            await interaction.user.remove_roles(rooli)
            await interaction.response.send_message(f"Poistin roolin: **{rooli.name}**", ephemeral=True)
        else:
            await interaction.user.add_roles(rooli)
            await interaction.response.send_message(f"Annoin roolin: **{rooli.name}** ✨", ephemeral=True)

    @discord.ui.button(label="Ota Striimaaja-rooli 🎥", style=discord.ButtonStyle.primary, custom_id="teras_stream_btn")
    async def stream(self, interaction: discord.Interaction, button: discord.ui.Button):
        rooli = interaction.guild.get_role(self.stream_id)
        if not rooli: return await interaction.response.send_message("❌ Roolia ei löydy!", ephemeral=True)

        if rooli in interaction.user.roles:
            await interaction.user.remove_roles(rooli)
            await interaction.response.send_message(f"Poistin roolin: **{rooli.name}**", ephemeral=True)
        else:
            await interaction.user.add_roles(rooli)
            await interaction.response.send_message(f"Annoin roolin: **{rooli.name}** 🎥", ephemeral=True)

# --- PÄÄ-MODUULI ---
class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        # Alustetaan napit tietokannasta restartin jälkeen
        if self.bot.config_col:
            cursor = self.bot.config_col.find({"welcome_config": {"$exists": True}})
            async for config in cursor:
                w = config["welcome_config"]
                self.bot.add_view(TervetuloaNapit(w["member_role"], w["streamer_role"]))

    async def luo_embed(self, member, guild):
        config = await self.bot.config_col.find_one({"guild_id": guild.id})
        if not config or "welcome_config" not in config:
            return None, None, None

        w = config["welcome_config"]
        viesti = w.get("custom_message", f"Kiva saada sinut mukaan **{guild.name}**-palvelimelle!")

        embed = discord.Embed(
            title=f"👋 Tervetuloa, {member.display_name}!",
            description=f"{viesti}\n\nOlet palvelimen **{guild.member_count}.** jäsen. ✨",
            color=0x2ecc71,
            timestamp=discord.utils.utcnow()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text="TeräsBot Yhteisö")
        
        view = TervetuloaNapit(w["member_role"], w["streamer_role"])
        return embed, view, w["channel_id"]

    @commands.Cog.listener()
    async def on_member_join(self, member):
        embed, view, channel_id = await self.luo_embed(member, member.guild)
        if embed:
            kanava = member.guild.get_channel(channel_id)
            if kanava:
                await kanava.send(content=member.mention, embed=embed, view=view)

    # --- KOMENNOT ---

    @app_commands.command(name="aseta_tervetuloa", description="📍 Määritä kanava ja napilla annettavat roolit")
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel, jasen: discord.Role, striimaaja: discord.Role):
        data = {
            "channel_id": kanava.id,
            "member_role": jasen.id,
            "streamer_role": striimaaja.id,
            "custom_message": f"Hienoa saada sinut mukaan **{interaction.guild.name}** -yhteisöön!"
        }
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"welcome_config": data}},
            upsert=True
        )
        self.bot.add_view(TervetuloaNapit(jasen.id, striimaaja.id))
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="aseta_tervetuloviesti", description="📝 Muokkaa tervetuloviestin tekstiä")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_msg(self, interaction: discord.Interaction, viesti: str):
        result = await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"welcome_config.custom_message": viesti}}
        )
        if result.matched_count > 0:
            await interaction.response.send_message(f"✅ Viesti päivitetty!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Aja ensin `/aseta_tervetuloa`!", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa miltä ilmoitus näyttää")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, interaction: discord.Interaction):
        embed, view, channel_id = await self.luo_embed(interaction.user, interaction.guild)
        if not embed:
            return await interaction.response.send_message("❌ Konfiguraatiota ei löydy. Aja `/aseta_tervetuloa`!", ephemeral=True)
        
        testi_kanava = interaction.guild.get_channel(channel_id)
        if testi_kanava:
            await testi_kanava.send(content=f"**TESTI:** {interaction.user.mention}", embed=embed, view=view)
            await interaction.response.send_message(f"✅ Testi lähetetty kanavalle {testi_kanava.mention}!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Asetettua kanavaa ei löydy!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
