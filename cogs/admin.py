import discord
from discord.ext import commands
from discord import app_commands
import os  # TÄRKEÄ: Tämä piti lisätä!

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_twitch_user_id(self, nickname):
        """Hakee numeerisen ID:n Twitch-nimen perusteella."""
        if not self.bot.twitch_token: await self.bot.get_twitch_token()
        headers = {
            "Client-ID": os.getenv("TWITCH_ID"),
            "Authorization": f"Bearer {self.bot.twitch_token}"
        }
        url = f"https://api.twitch.tv/helix/users?login={nickname}"
        async with self.bot.session.get(url, headers=headers) as resp:
            data = await resp.json()
            if data.get("data") and len(data["data"]) > 0:
                return data["data"][0]["id"]
        return None

    @app_commands.command(name="tila", description="📊 Tarkista botin tekninen tila ja seurannat")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        t_m = await self.bot.twitch_col.count_documents({})
        k_m = await self.bot.kick_col.count_documents({})
        embed = discord.Embed(title="📊 Järjestelmän tila", color=0x2ecc71)
        embed.add_field(name="Seurannat", value=f"Twitch: `{t_m}`\nKick: `{k_m}`", inline=True)
        embed.add_field(name="Viive", value=f"`{round(self.bot.latency * 1000)}ms`", inline=True)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot — Ohjekirja", color=0x2d55ff)
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna` • `/jaahy` • `/tila` 📊", inline=False)
        embed.add_field(name="🎥 Striimit", value="`/rooli_seurantaan` • `/poista` • `/nollaa`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`/aseta_kanava` • `/aseta_tervetuloa` • `/testaa_tervetuloa` ✅", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Lisää roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        lisatty, virheet = 0, 0
        await self.bot.admin_log(f"🛠️ **Massaseuranta:** Käsitellään rooli: {rooli.name}")

        for member in rooli.members:
            if member.bot: continue
            nimi = member.name.lower()
            user_id = await self.get_twitch_user_id(nimi)
            
            if user_id:
                await self.bot.twitch_col.update_one(
                    {"guild_id": interaction.guild.id, "twitch_id": user_id},
                    {"$set": {"nimi": nimi, "lisatty_by": interaction.user.name}},
                    upsert=True
                )
                await self.bot.subscribe_twitch(user_id)
                lisatty += 1
            else:
                virheet += 1

        await self.bot.admin_log(f"✅ **Valmis:** Lisätty {lisatty} kanavaa, epäonnistui {virheet}.")
        await interaction.followup.send(f"✅ Seuranta aktivoitu **{lisatty}** jäsenelle.")

    @app_commands.command(name="aseta_kanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"announcement_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ilmoituskanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_tervetuloa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="testaa_tervetuloa")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        self.bot.dispatch('member_join', interaction.user)
        await interaction.response.send_message("🚀 Testiviesti laukaistu!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
