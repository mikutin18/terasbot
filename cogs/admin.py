import discord
from discord import app_commands
from discord.ext import commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ohje", description="📖 Näytä kaikki komennot automaattisesti")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🤖 TeräsBot — Ohjekirja", color=0x2d55ff)
        all_commands = self.bot.tree.get_commands()
        categories = {}

        for cmd in all_commands:
            cog_name = "Muut"
            for cog in self.bot.cogs.values():
                if cmd.name in [c.name for c in cog.get_app_commands()]:
                    cog_name = cog.qualified_name
                    break
            if cog_name not in categories: categories[cog_name] = []
            categories[cog_name].append(f"`/{cmd.name}`")

        for cat, cmds in sorted(categories.items()):
            embed.add_field(name=f"📦 {cat} ({len(cmds)})", value=" ".join(cmds), inline=False)
        
        embed.set_footer(text=f"Yhteensä {len(all_commands)} komentoa")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="force_sync")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ {len(synced)} komentoa synkronoitu!")

    @app_commands.command(name="bot_restart")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔄 Uudelleenkäynnistys...", ephemeral=True)
        os._exit(0)

    async def update_config(self, g_id, key, val):
        await self.bot.config_col.update_one({"guild_id": g_id}, {"$set": {key: str(val)}}, upsert=True)

    @app_commands.command(name="aseta_kysymyskanava")
    async def set_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.update_config(interaction.guild_id, "question_channel", kanava.id)
        await interaction.response.send_message(f"✅ AI-kanava: {kanava.mention}")

    @app_commands.command(name="aseta_tervetulokanava")
    async def set_w(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.update_config(interaction.guild_id, "welcome_channel", kanava.id)
        await interaction.response.send_message(f"✅ Tervetulo-kanava: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava")
    async def set_l(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.update_config(interaction.guild_id, "log_channel", kanava.id)
        await interaction.response.send_message(f"✅ Lokikanava: {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava")
    async def set_t(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.update_config(interaction.guild_id, "twitch_announce_channel", kanava.id)
        await interaction.response.send_message(f"✅ Striimikanava: {kanava.mention}")

    @app_commands.command(name="tikettipaneeli")
    async def ticket(self, interaction: discord.Interaction):
        await interaction.response.send_message("🎫 Tikettijärjestelmä alustettu (Beta)")

async def setup(bot): await bot.add_cog(Admin(bot))
