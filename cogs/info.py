import discord
from discord import app_commands
from discord.ext import commands
import time

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()
        # Sinun User ID:si (Päivitetty kuvakaappauksestasi)
        self.owner_id = 398595888953557002 

    @app_commands.command(name="ohje", description="📜 Listaus kaikista komennoista")
    @app_commands.describe(nayta_kaikki="Valitse 'False' luodaksesi julkisen, kiinnitettävän ohjeen ilman salaisia komentoja.")
    async def help_cmd(self, interaction: discord.Interaction, nayta_kaikki: bool = True):
        # Tarkistetaan onko käyttäjä omistaja JA haluaako hän nähdä kaiken
        is_owner_view = (interaction.user.id == self.owner_id) and nayta_kaikki
        
        embed = discord.Embed(
            title="📜 TeräsBot Ohjekirja", 
            description="Tässä on kooste tärkeimmistä komennoista ryhmittäin:", 
            color=0x2ecc71 if not is_owner_view else 0xffd700
        )

        # LISÄTÄÄN LOGO: Asetetaan botin oma profiilikuva thumbnailiksi
        if self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)
        
        # --- PERUSKATEGORIAT (Näkyvät aina kaikille) ---
        embed.add_field(name="🧠 Tekoäly & Viihde", value="`/vitsi`, `/sää`, `/noppa`, `/testi_kysymys`", inline=False)
        embed.add_field(name="🎵 Musiikki", value="`/soita`, `/pysäytä`, `/liity`", inline=False)
        embed.add_field(name="📺 Striimit", value="`/twitch lisaa`, `/kick lisaa`, `/striimi_kanava`", inline=False)
        embed.add_field(name="🛡️ Moderointi", value="`/tyhjenna`, `/banni`, `/jaahy`, `/aseta_lokikanava`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`/ai_asetukset`, `/aseta_ai_kanava`, `/force_sync`", inline=False)
        
        # --- SALAISET KOMENNOT (Vain jos omistaja ja valittu True) ---
        if is_owner_view:
            embed.add_field(
                name="🛠️ KEHITTÄJÄTYÖKALUT (Salainen)", 
                value="`/bot_restart`, `/palvelimet`, `/broadcast`, `/blacklist_lisaa`, `/ping`, `/bot_info`", 
                inline=False
            )
            embed.set_footer(text="💡 Kehittäjänäkymä aktivoitu. Viesti on salainen (ephemeral).")
            # Lähetetään vain sinulle näkyvänä (salainen)
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            # TÄMÄ ON SE JULKINEN VERSIO JONKA VOIT KIINNITTÄÄ
            embed.set_footer(text="Vinkki: Kirjoita / ja komennon nimi nähdäksesi tarkemmat ohjeet.")
            # Lähetetään julkisena viestinä, jonka voi kiinnittää (pin)
            await interaction.response.send_message(embed=embed, ephemeral=False)

    @app_commands.command(name="ping", description="🏓 Tarkista botin viive")
    async def ping(self, interaction: discord.Interaction):
        latenssi = round(self.bot.latency * 1000)
        await interaction.response.send_message(f"🏓 Pong! Viive: **{latenssi}ms**")

    @app_commands.command(name="bot_info", description="🤖 Tietoa botin tilasta ja tekniikasta")
    async def b_info(self, interaction: discord.Interaction):
        uptime = time.strftime("%Hh %Mm %Ss", time.gmtime(time.time() - self.start_time))
        
        embed = discord.Embed(title="🤖 TeräsBot v3.0", color=0x2d55ff)
        
        # Lisätään logo myös tähän
        if self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)
            
        embed.add_field(name="Tekniikka", value="Python & Discord.py\nGemini 3 Flash AI", inline=True)
        embed.add_field(name="Tilastot", value=f"Palvelimia: {len(self.bot.guilds)}\nUptime: {uptime}", inline=True)
        embed.set_footer(text="Kehittäjä: Miku Sojakka | 2026")
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Info(bot))
