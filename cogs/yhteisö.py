import discord
from discord import app_commands
from discord.ext import commands

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- TERVETULOVIASTI ---
    @commands.Cog.listener()
    async def on_member_join(self, member):
        conf = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        ch_id = conf.get("welcome_channel") if conf else None
        ch = self.bot.get_channel(int(ch_id)) if ch_id else None
        
        if ch:
            embed = discord.Embed(
                title="👋 Tervetuloa palvelimelle!",
                description=f"Tervetuloa {member.mention}! Mukava saada sinut mukaan yhteisöön.",
                color=0x2ecc71
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            embed.set_footer(text=f"Jäsen nro: {member.guild.member_count}")
            await ch.send(embed=embed)

    # --- KOMENNOT ---
    @app_commands.command(name="aseta_tervetuloa", description="📍 Aseta kanava uusille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_welcome(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"welcome_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetuloviestit ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="tunnustus", description="🕵️ Lähetä anonyymi tunnustus")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        # Ephemeral viesti näkyy vain lähettäjälle
        await interaction.response.send_message("🕵️ Tunnustuksesi on lähetetty anonyymisti.", ephemeral=True)
        
        embed = discord.Embed(
            title="🕵️ Anonyymi tunnustus",
            description=viesti,
            color=0x34495e
        )
        await interaction.channel.send(embed=embed)

    @app_commands.command(name="kysely", description="📊 Luo nopea kyllä/ei kysely")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(
            title="📊 Kysely",
            description=kysymys,
            color=0x9b59b6
        )
        embed.set_footer(text=f"Kyselyn aloitti: {interaction.user.display_name}")
        
        # Slash-komennon vastaus pitää noutaa, jotta siihen voi lisätä reaktiot
        await interaction.response.send_message(embed=embed)
        viesti = await interaction.original_response()
        await viesti.add_reaction("✅")
        await viesti.add_reaction("❌")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
