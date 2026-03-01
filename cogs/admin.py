import discord
from discord.ext import commands
from discord import app_commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def get_twitch_cog(self):
        """Hakee Twitch-moduulin, jotta voimme käyttää sen reaaliaikaisia toimintoja."""
        return self.bot.get_cog("Twitch")

    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja",
            description="Tässä on kattava listaus komennoista. Kaikki komennot alkavat `/`.",
            color=discord.Color.blue()
        )
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna` • `/jaahy` • `/potki` • `/banni` • `/unban`", inline=False)
        embed.add_field(name="🎥 Twitch-seuranta", value="`/twitch_lisaa` • `/rooli_seurantaan` • `/poista` • `/nollaa`", inline=False)
        embed.add_field(name="⚙️ Admin-asetukset", value="`/aseta_kanava` • `/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_striimaajarooli`", inline=False)
        embed.add_field(name="📊 Muuta", value="`/tila` • `/ping` • `/kysely` • `/tiketti`", inline=False)
        embed.set_footer(text="TeräsBot ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_jasenrooli", description="Aseta rooli, jonka saa 'Jäsen'-napista")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooliksi asetettu: {rooli.name}")

    @app_commands.command(name="aseta_striimaajarooli", description="Aseta rooli, jonka saa 'Striimaaja'-napista")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooliksi asetettu: {rooli.name}")

    @app_commands.command(name="aseta_kanava", description="Aseta kanava johon striimi-ilmoitukset tulevat")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimi-ilmoitukset ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="aseta_tervetuloa", description="Aseta kanava uusille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetuloviestit ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="rooli_seurantaan", description="Lisää roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        twitch_cog = self.get_twitch_cog()
        if not twitch_cog:
            return await interaction.followup.send("❌ Twitch-moduuli ei ole ladattu.")

        nimet = [m.name for m in rooli.members if not m.bot][:100]
        if not nimet:
            return await interaction.followup.send("⚠️ Roolissa ei ole ihmisjäseniä.")

        found_users = await twitch_cog.hae_twitch_users(nimet)
        lisatty = 0
        for u in found_users:
            await self.bot.twitch_col.update_one(
                {"guild_id": interaction.guild.id, "twitch_id": u["id"]},
                {"$set": {"nimi": u["login"], "guild_id": interaction.guild.id}},
                upsert=True
            )
            await twitch_cog.tilaa_striimi_tapahtumat(u["id"])
            lisatty += 1
        await interaction.followup.send(f"✅ Lisätty **{lisatty}** jäsentä seurantaan roolista {rooli.name}.")

    @app_commands.command(name="tila", description="📊 Botin tila ja seurannat")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        t_m = await self.bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
        embed = discord.Embed(title="📊 Palvelimen tila", color=discord.Color.green())
        embed.add_field(name="Seurannat", value=f"Twitch: `{t_m}`", inline=True)
        embed.add_field(name="Ping", value=f"`{round(self.bot.latency * 1000)}ms`", inline=True)
        await interaction.followup.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Admin(bot))
