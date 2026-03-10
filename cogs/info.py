import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Varmista, että tämä on sinun ID-numerosi
        self.owner_id = 1467498145041744165 

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista komennoista")
    async def help_command(self, interaction: discord.Interaction):
        # --- JULKINEN OHJE (Kaikille näkyvä) ---
        embed = discord.Embed(
            title="TeräsBot - Ohjekirja",
            description="Tässä on listaus kaikista käytettävissä olevista komennoista kategorioittain.",
            color=0x2ecc71
        )
        
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna`, `/banni`, `/potki`, `/jaahy`, `/vankila`, `/wanted`", inline=False)
        embed.add_field(name="🎶 Musiikki", value="`/soita`, `/pysäytä`, `/liity`", inline=False)
        embed.add_field(name="🤖 AI & Viihde", value="`/vitsi`, `/ennustus`, `/noppa`, `/tunnustus`, `/kysely`", inline=False)
        embed.add_field(name="📢 Striimit & Asetukset", value="`/striimi_kanava`, `/twitch lisaa`, `/aseta_tervetuloa`, `/aseta_jasen_rooli`", inline=False)
        embed.add_field(name="ℹ️ Info", value="`/ping`, `/bot_info`", inline=False)
        
        embed.set_footer(text="Käytä /komento suorittaaksesi toiminnon.")

        # Lähetetään julkinen ohje
        await interaction.response.send_message(embed=embed)

        # --- SALAINEN KEHITTÄJÄNÄKYMÄ ---
        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(
                title="🛠️ KEHITTÄJÄTYÖKALUT (Salainen)",
                description="Tämä näkymä on aktivoitu vain botin kehittäjälle.",
                color=0x34495e
            )
            dev_embed.add_field(
                name="Hallinta", 
                value="`/bot_restart`, `/palvelimet`, `/broadcast`, `/leave_guild` \n`/force_sync`, `/blacklist_lisaa`", 
                inline=False
            )
            dev_embed.add_field(
                name="Tekniset AI-asetukset",
                value="`/ai_asetukset`, `/aseta_ai_kanava`, `/aseta_paivankysymys`",
                inline=False
            )
            dev_embed.add_field(
                name="Järjestelmä",
                value="`/bot_stats`, `/aseta_lokikanava`, `/lokit_tila` ",
                inline=False
            )
            dev_embed.set_footer(text="💡 Kehittäjänäkymä aktivoitu. Viesti on salainen (ephemeral).")
            
            # Lähetetään salainen viesti perään (vain kehittäjälle)
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

    @app_commands.command(name="ping", description="🏓 Tarkista botin viive")
    async def ping(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🏓 Pong! Viive: **{round(self.bot.latency * 1000)}ms**")

    @app_commands.command(name="bot_info", description="🤖 Tietoa botista")
    async def bot_info(self, interaction: discord.Interaction):
        embed = discord.Embed(title="TeräsBot 2026", color=0x3498db)
        embed.add_field(name="Kehittäjä", value="Terasmieslive", inline=True)
        embed.add_field(name="Versio", value="2.1.0 (AI Enhanced)", inline=True)
        embed.set_footer(text="Kiitos kun käytät TeräsBottia!")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Info(bot))
