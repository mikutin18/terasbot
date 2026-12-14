import discord
from discord import app_commands
from discord.ext import commands
import math
import datetime

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="apua", description="Katso TerasBotin reaaliaikainen ohjekirja")
    async def apua(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="TerasBot Reaaliaikainen Ohjekirja", 
            description="Tassa on automaattisesti paivittyva listaus kaikista botin aktiivisista komennoista.",
            color=0x2b2d31
        )

        komennot = sorted(self.bot.tree.get_commands(), key=lambda c: c.name)

        if not komennot:
            embed.add_field(name="Ei komentoja", value="Komentoja ei loytynyt.", inline=False)
        else:
            komento_teksti = ""
            for cmd in komennot:
                kuvaus = cmd.description if cmd.description else "Ei kuvausta."
                komento_teksti += f"• **/{cmd.name}** – {kuvaus}\n"

            if len(komento_teksti) > 1024:
                chunk_size = 1024
                chunks = [komento_teksti[i:i+chunk_size] for i in range(0, len(komento_teksti), chunk_size)]
                for idx, chunk in enumerate(chunks):
                    embed.add_field(name=f"Komennot (osa {idx+1})", value=chunk, inline=False)
            else:
                embed.add_field(name="Kaikki komennot", value=komento_teksti, inline=False)

        embed.set_footer(text=f"TerasBot v2.5 | Pyytaja: {interaction.user.name}")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="ping", description="Tarkista botin vasteaika")
    async def ping(self, interaction: discord.Interaction):
        latency = self.bot.latency
        
        if math.isnan(latency) or math.isinf(latency):
            return await interaction.response.send_message(
                "Vasteaikaa lasketaan vielä... Kokeile sekunnin kuluttua uudelleen!", 
                ephemeral=True
            )
            
        latenssi = round(latency * 1000)
        vari = 0x2ecc71 if latenssi < 150 else 0xe74c3c
        
        embed = discord.Embed(
            title="Pong!",
            description=f"Botin vasteaika: **{latenssi}ms**",
            color=vari
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="palaute", description="Laheta palautetta botin kehittajalle")
    @app_commands.describe(viesti="Kirjoita tähän palautteesi, kehitysehdotuksesi tai raporttisi")
    async def palaute(self, interaction: discord.Interaction, viesti: str):
        await interaction.response.defer(ephemeral=True)
        
        app_info = await self.bot.application_info()
        
        if app_info.team:
            kehittaja = app_info.team.owner
            if not kehittaja:
                kehittaja = app_info.team.members[0].user
        else:
            kehittaja = app_info.owner
        
        embed = discord.Embed(
            title="Uusi palaute TerasBotista",
            description=viesti,
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_footer(text=f"Lahettaja: {interaction.user.name} ({interaction.user.id})")
        
        try:
            await kehittaja.send(embed=embed)
            await interaction.followup.send("Kiitos palautteesta! Se on toimitettu kehittäjän DM:ään.", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("Palautetta ei voitu toimittaa, koska kehittäjän DM-viestit ovat suljettuina.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"Lahetys epaonnistui virheen vuoksi. (Virhe: {str(e)[:40]})", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Info(bot))