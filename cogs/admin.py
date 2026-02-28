import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä botin ohjeet")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot - Ohjeet", color=discord.Color.blue())
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna` `/jaahy` `/potki` `/tila`", inline=False)
        embed.add_field(name="🎥 Striimit", value="`/twitch_lisaa` `/rooli_seurantaan` `/poista` `/nollaa`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`/aseta_tervetuloa` `/aseta_kanava` `/aseta_jasenrooli` `/aseta_striimaajarooli` `/massaroolitus`", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="tila", description="📊 Botin tila")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        t_m = await self.bot.twitch_col.count_documents({})
        embed = discord.Embed(title="📊 Tila", color=discord.Color.green())
        embed.add_field(name="Seurannat", value=f"Twitch: {t_m}")
        embed.add_field(name="Ping", value=f"{round(self.bot.latency * 1000)}ms")
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Lisää roolin jäsenet seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        l, j = 0, 0
        for m in rooli.members:
            n = m.name.lower()
            ex = await self.bot.twitch_col.find_one({"guild_id": interaction.guild.id, "nimi": n})
            if not ex:
                await self.bot.twitch_col.insert_one({"guild_id": interaction.guild.id, "nimi": n, "lisatty_by": interaction.user.name})
                l += 1
            else: j += 1
        await interaction.followup.send(f"✅ Valmis! Lisätty: {l}, Jo listalla: {j}")

    @app_commands.command(name="aseta_tervetuloa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava: {kanava.mention}")

    @app_commands.command(name="aseta_kanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"announcement_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ilmoituskanava: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli: **{rooli.name}**")

    @app_commands.command(name="massaroolitus")
    @app_commands.choices(rooli_tyyppi=[
        app_commands.Choice(name="Jäsen", value="member_role_id"),
        app_commands.Choice(name="Striimaaja", value="streamer_role_id")
    ])
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli_tyyppi: app_commands.Choice[str]):
        await interaction.response.defer(ephemeral=True)
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        if not config or rooli_tyyppi.value not in config:
            return await interaction.followup.send("❌ Roolia ei ole asetettu!")
        rooli = interaction.guild.get_role(int(config[rooli_tyyppi.value]))
        count = 0
        for m in interaction.guild.members:
            if not m.bot and rooli not in m.roles:
                try:
                    await m.add_roles(rooli)
                    count += 1
                except: continue
        await interaction.followup.send(f"✅ Annettiin **{rooli.name}** {count} jäsenelle.")

    @app_commands.command(name="poista")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi.lower()})
        await interaction.response.send_message(f"🗑️ Poistettu: {nimi}")

    @app_commands.command(name="nollaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ Seurannat nollattu.")

async def setup(bot):
    await bot.add_cog(Admin(bot))
