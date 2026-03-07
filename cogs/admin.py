import discord
from discord import app_commands
from discord.ext import commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # KORVAA TÄMÄ OMALLA DISCORD-ID:LLÄSI
        self.owner_id = 398595888953557002

    @app_commands.command(name="ohje", description="📖 Näytä kaikki botin komennot")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot — Ohjekirja",
            description="Kaikki järjestelmät toiminnassa. Tässä listaus julkisista komennoista.",
            color=0x2d55ff
        )

        all_commands = self.bot.tree.get_commands()
        categories = {}

        for cmd in all_commands:
            # 🕵️ SALAINEN EHTO: Älä näytä 'palvelimet'-komentoa ohjeessa
            if cmd.name == "palvelimet":
                continue

            cog_name = "Muut"
            for cog in self.bot.cogs.values():
                if cmd.name in [c.name for c in cog.get_app_commands()]:
                    cog_name = cog.qualified_name
                    break
            
            if cog_name not in categories:
                categories[cog_name] = []
            categories[cog_name].append(f"`/{cmd.name}`")

        for cat, cmds in sorted(categories.items()):
            embed.add_field(
                name=f"📦 {cat} ({len(cmds)})",
                value=" ".join(cmds),
                inline=False
            )

        # Lasketaan julkiset komennot (ilman salaisia)
        public_count = sum(len(c) for c in categories.values())
        embed.set_footer(text=f"Yhteensä {public_count} komentoa • TeräsBot 2026")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="palvelimet", description="🕵️ Listaa kaikki botin palvelimet (Vain omistajalle)")
    @app_commands.default_permissions(administrator=True)
    async def list_guilds(self, interaction: discord.Interaction):
        # Tarkistetaan onko käyttäjä botin omistaja
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Komento on tarkoitettu vain botin kehittäjälle.", ephemeral=True)

        embed = discord.Embed(title="🌐 TeräsBotin palvelimet", color=0x2d55ff)
        guilds_data = [f"• **{g.name}** (ID: `{g.id}`) - 👥 {g.member_count}" for g in self.bot.guilds]
        
        embed.description = "\n".join(guilds_data)[:4000]
        embed.set_footer(text=f"Yhteensä: {len(self.bot.guilds)} palvelinta")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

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

    # --- ASETUKSET TIETOKANTAAN ---
    async def update_config(self, guild_id, key, value):
        await self.bot.config_col.update_one(
            {"guild_id": guild_id},
            {"$set": {key: str(value)}},
            upsert=True
        )

    @app_commands.command(name="aseta_kysymyskanava")
    async def set_q(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.update_config(interaction.guild_id, "question_channel", kanava.id)
        await interaction.response.send_message(f"✅ AI-kanava tallennettu: {kanava.mention}")

    @app_commands.command(name="aseta_tervetulokanava")
    async def set_w(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.update_config(interaction.guild_id, "welcome_channel", kanava.id)
        await interaction.response.send_message(f"✅ Tervetulokanava tallennettu: {kanava.mention}")

    @app_commands.command(name="aseta_lokikanava")
    async def set_l(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.update_config(interaction.guild_id, "log_channel", kanava.id)
        await interaction.response.send_message(f"✅ Lokikanava tallennettu: {kanava.mention}")

    @app_commands.command(name="aseta_twitchkanava")
    async def set_t(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.update_config(interaction.guild_id, "twitch_announce_channel", kanava.id)
        await interaction.response.send_message(f"✅ Striimikanava tallennettu: {kanava.mention}")

async def setup(bot):
    if bot.get_cog("Admin"):
        await bot.remove_cog("Admin")
    await bot.add_cog(Admin(bot))

