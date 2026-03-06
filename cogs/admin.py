import discord
from discord import app_commands
from discord.ext import commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä kaikki botin komennot automaattisesti")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot — Älykäs Ohjekirja",
            description="Tässä on listaus kaikista tällä hetkellä aktiivisista komennoista.",
            color=0x2d55ff
        )

        # Haetaan kaikki rekisteröidyt komennot botin puusta
        all_commands = self.bot.tree.get_commands()
        
        # Luodaan sanakirja kategorioille (Cogs)
        categories = {}

        for cmd in all_commands:
            # Etsitään mihin moduuliin (Cog) komento kuuluu
            cog_name = "Muut"
            for cog in self.bot.cogs.values():
                if cmd.name in [c.name for c in cog.get_app_commands()]:
                    cog_name = cog.qualified_name
                    break
            
            if cog_name not in categories:
                categories[cog_name] = []
            categories[cog_name].append(f"`/{cmd.name}`")

        # Lisätään kategoriat embediin
        for cat, cmds in sorted(categories.items()):
            embed.add_field(
                name=f"📦 {cat} ({len(cmds)})",
                value=" ".join(cmds),
                inline=False
            )

        embed.set_footer(text=f"Yhteensä {len(all_commands)} komentoa • TeräsBot 2026")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="force_sync", description="🔄 Pakota komentojen päivitys")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ **LUKEMA:** {len(synced)} komentoa synkronoitu!")

    @app_commands.command(name="bot_restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...", ephemeral=True)
        os._exit(0)

    # Asetuskomentoja (nämä näkyvät nyt automaattisesti Admin-kategoriassa)
    @app_commands.command(name="aseta_kysymyskanava")
    async def set_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_tervetulokanava")
    async def set_w(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava")
    async def set_l(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava")
    async def set_t(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await interaction.response.send_message(f"✅ Asetettu: {kanava.mention}")

async def setup(bot):
    if bot.get_cog("Admin"):
        await bot.remove_cog("Admin")
    await bot.add_cog(Admin(bot))
