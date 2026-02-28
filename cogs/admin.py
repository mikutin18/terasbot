import discord
from discord.ext import commands
from discord import app_commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_twitch_user_id(self, nickname):
        """Muuntaa Twitch-käyttäjänimen numeeriseksi ID:ksi API-kyselyllä."""
        if not self.bot.twitch_token: 
            await self.bot.get_twitch_token()
            
        headers = {
            "Client-ID": os.getenv("TWITCH_ID"),
            "Authorization": f"Bearer {self.bot.twitch_token}"
        }
        async with self.bot.session.get(f"https://api.twitch.tv/helix/users?login={nickname}", headers=headers) as resp:
            data = await resp.json()
            if data.get("data") and len(data["data"]) > 0:
                return data["data"][0]["id"]
        return None

    @app_commands.command(name="rooli_seurantaan", description="Lisää koko roolin jäsenet Twitch-seurantaan automaattisesti")
    @app_commands.checks.has_permissions(administrator=True)
    async def rooli_seurantaan(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        lisatty, virheet = 0, 0
        
        for member in rooli.members:
            if member.bot: continue
            nimi = member.name.lower()
            
            # Haetaan ID ja aktivoidaan tilaus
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
                
        await interaction.followup.send(f"✅ Seuranta aktivoitu **{lisatty}** striimaajalle. (Virheet: {virheet})")

    @app_commands.command(name="ohje", description="📖 Näytä botin täydellinen ohjekirja")
    async def ohje(self, interaction: discord.Interaction):
        # ... (Sama siisti Embed-ohje kuin aiemmin) ...
        embed = discord.Embed(title="🤖 TeräsBot — Ohjekirja", color=0x2d55ff)
        embed.add_field(name="🎥 Striimit", value="`/twitch_lisaa` • `/rooli_seurantaan` • `/poista`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`/aseta_kanava` • `/aseta_tervetuloa` • `/testaa_tervetuloa`", inline=False)
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Admin(bot))
