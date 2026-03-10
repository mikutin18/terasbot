import discord
from discord import app_commands
from discord.ext import commands

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Sinun ID:si
        self.owner_id = 1467498145041744165 

    @app_commands.command(name="ohje", description="📖 Täydellinen ohjekirja kaikista komennoista")
    async def help_command(self, interaction: discord.Interaction):
        # --- JULKINEN OHJE ---
        embed = discord.Embed(
            title="TeräsBot — Täydellinen Ohjekirja",
            description="Tässä on listaus kaikista komennoista ja niiden toiminnoista.",
            color=0x2ecc71
        )
        
        embed.add_field(name="🛡️ Moderointi", value="`/vankila`, `/wanted`, `/tyhjenna`, `/jaahy`, `/banni`, `/unban` \n`/lokit_tila`, `/aseta_lokikanava` ", inline=False)
        
        embed.add_field(name="📺 Striimit (Twitch & Kick)", value="`/massatwitch`, `/twitch_lisaa`, `/twitch_lista`, `/twitch_tyhjenna`, `/kick_lista` ", inline=False)
        
        embed.add_field(name="🎲 Viihde & Fun", value="`/noppa`, `/kolikko`, `/rakkausmittari`, `/lause`, `/lapsaise`, `/vitsi`, `/ennustus` ", inline=False)
        
        embed.add_field(name="⚙️ Järjestelmä & Hallinta", value="`/synkkaa`, `/restart`, `/tikettipaneeli`, `/tunnustus`, `/kysely`, `/paivankysymys` ", inline=False)
        
        embed.add_field(name="🎵 Musiikki", value="`/soita`, `/pysäytä`, `/jono`, `/liity` ", inline=False)

        embed.set_footer(text="TeräsBot 2026 • Kaikki järjestelmät OK")
        
        await interaction.response.send_message(embed=embed)

        # --- SALAINEN KEHITTÄJÄNÄKYMÄ (Vain sinulle) ---
        if interaction.user.id == self.owner_id:
            dev_embed = discord.Embed(
                title="🛠️ KEHITTÄJÄTYÖKALUT (Salainen)",
                description="Komennot järjestelmän syvälliseen hallintaan.",
                color=0x34495e
            )
            dev_embed.add_field(name="Hallinta", value="`/reboot`, `/palvelimet`, `/broadcast`, `/force_sync`, `/blacklist_lisaa` ", inline=False)
            dev_embed.add_field(name="AI-Tekniset", value="`/ai_asetukset`, `/aseta_ai_kanava`, `/aseta_paivankysymys` ", inline=False)
            dev_embed.add_field(name="Status", value="`/statsit`, `/ping`, `/tietoa` ", inline=False)
            dev_embed.set_footer(text="💡 Tämä näkymä on vain omistajalle.")
            
            await interaction.followup.send(embed=dev_embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))
