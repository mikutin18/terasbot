import discord
from discord.ext import commands
from discord import app_commands
import os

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

    @app_commands.command(name="ohje", description="📖 Näytä botin ohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot - Ohjekirja", color=0x2d55ff)
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna` • `/jaahy` • `/tila`", inline=False)
        embed.add_field(name="🎥 Striimit", value="`/rooli_seurantaan` • `/twitch_lisaa` • `/poista`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`/aseta_kanava` • `/aseta_tervetuloa` • `/testaa_tervetuloa`", inline=False)
        embed.set_footer(text="Admin-logit ohjattu lokikanavalle.")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="rooli_seurantaan", description="Lisää roolin jäsenet Twitch-seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        lisatty, virheet = 0, 0
        
        await self.bot.admin_log(f"🛠️ **Massaseuranta:** Aloitetaan roolin {rooli.name} lisäys...")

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
                await self.bot.admin_log(f"⚠️ **Virhe:** Käyttäjää '{nimi}' ei löytynyt Twitchistä.")

        await self.bot.admin_log(f"✅ **Massaseuranta valmis:** Lisätty {lisatty}, epäonnistui {virheet}.")
        await interaction.followup.send(f"✅ Valmis! Aktivoitu seuranta **{lisatty}** jäsenelle.")

    @app_commands.command(name="aseta_kanava", description="Aseta ilmoituskanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_kanava(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"announcement_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Ilmoitukset ohjattu kanavalle: {kanava.mention}")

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
