import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # SINUN DISCORD ID:
        self.owner_id = 398595888953557002 

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista komennoista")
    async def help_command(self, interaction: discord.Interaction):
        # JULKINEN OHJE
        embed = discord.Embed(title="TeräsBot - Ohjekirja", color=0x2ecc71)
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna`, `/banni`, `/potki`, `/jaahy`, `/vankila`, `/wanted`", inline=False)
        embed.add_field(name="🎶 Musiikki", value="`/soita`, `/pysäytä`, `/liity`", inline=False)
        embed.add_field(name="🤖 AI & Viihde", value="`/paivankysymys`, `/vitsi`, `/ennustus`, `/noppa`, `/tunnustus`, `/kysely`", inline=False)
        embed.add_field(name="📢 Striimit & Asetukset", value="`/striimi_kanava`, `/twitch lisaa`, `/aseta_tervetuloa`, `/aseta_jasen_rooli`, `/aseta_paivankysymys`", inline=False)
        embed.add_field(name="ℹ️ Info", value="`/ping`, `/tietoa`", inline=False)
        embed.set_footer(text="TeräsBot 2026")

        await interaction.response.send_message(embed=embed)

        # KEHITTÄJÄNÄKYMÄ (Vain sinulle)
        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(title="🛠️ KEHITTÄJÄTYÖKALUT (Salainen)", color=0x34495e)
            dev_embed.add_field(name="Hallinta", value="`/reboot`, `/palvelimet`, `/broadcast`, `/leave_guild`, `/force_sync`, `/blacklist_lisaa`", inline=False)
            dev_embed.add_field(name="Tekniset AI-asetukset", value="`/ai_asetukset`, `/aseta_ai_kanava` ", inline=False)
            dev_embed.add_field(name="Järjestelmä", value="`/statsit`, `/aseta_lokikanava`, `/lokit_tila` ", inline=False)
            dev_embed.set_footer(text="💡 Kehittäjänäkymä aktivoitu. Viesti on salainen muilta.")
            
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
