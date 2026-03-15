import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.owner_id = 398595888953557002

    @app_commands.command(name="status", description="📊 Tarkista järjestelmien tila")
    async def status(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        db_status = "✅ Yhdistetty" if self.bot.db is not None else "❌ Katkos"
        ai_status = "✅ Valmiina" if hasattr(self.bot, 'ai') and self.bot.ai is not None else "⚠️ Ei alustettu"
        ping = round(self.bot.latency * 1000)
        
        embed = discord.Embed(
            title="🤖 TeräsBot — Järjestelmäraportti", 
            color=0x3498db,
            timestamp=discord.utils.utcnow()
        )
        
        embed.add_field(name="Viive", value=f"📡 {ping}ms", inline=True)
        embed.add_field(name="Ympäristö", value="🚀 Render Pro", inline=True)
        embed.add_field(name="MongoDB", value=db_status, inline=False)
        embed.add_field(name="Gemini AI", value=ai_status, inline=False)
        
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.set_footer(text=f"Kysely: {interaction.user.name}")
        
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="ohje", description="📖 Näytä listaus kaikista komennoista")
    async def help_command(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        embed = discord.Embed(
            title="TeräsBot — Ohjekirja", 
            description="Tässä on kooste botin toiminnoista. Kaikki komennot alkavat `/`-merkillä.",
            color=0x2ecc71
        )
        
        # --- MODEROINTI ---
        embed.add_field(
            name="🛡️ Moderointi", 
            value="`/tyhjenna`, `/jaahy`, `/porttikielto`, `/unban`, `/potkut` ", 
            inline=False
        )
        
        # --- STRIIMIT (UUSI!) ---
        embed.add_field(
            name="📺 Twitch-automaatio", 
            value="`/twitch_kanava`, `/twitch_lisaa`, `/twitch_poista`, `/twitch_lista` ", 
            inline=False
        )
        
        # --- AI & YHTEISÖ ---
        embed.add_field(
            name="🤖 AI & Yhteisö", 
            value="`/kysy`, `/tikettipaneeli`, `/synttarit`, `/aseta_tervetuloa` ", 
            inline=False
        )
        
        # --- MUSIIKKI ---
        embed.add_field(
            name="🎵 Musiikki", 
            value="`/soita`, `/pysayta`, `/jono`, `/liity`, `/poistu` ", 
            inline=False
        )
        
        # --- VIIHDE ---
        embed.add_field(
            name="🎲 Viihde", 
            value="`/vitsi`, `/noppa`, `/rakkausmittari` ", 
            inline=False
        )
        
        embed.set_footer(text="TeräsBot 2026 • Versio 2.7.0 (Pro)")
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        await interaction.followup.send(embed=embed)

        # --- KEHITTÄJÄTYÖKALUT (VAIN TERÄSMIEHELLE) ---
        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(
                title="🛠️ KEHITTÄJÄPANEELI (Pro)", 
                description="Vain sinulle näkyvät diagnostiikkatyökalut.",
                color=0x00ffcc
            )
            
            dev_embed.add_field(
                name="Hallinta", 
                value="`/stats`, `/db_check`, `/servulista`, `/broadcast` ", 
                inline=False
            )
            
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
