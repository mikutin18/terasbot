import discord
from discord import app_commands
from discord.ext import commands
import io
import datetime

class Varmuuskopio(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="varmuuskopio", description="📦 Luo tekstipohjainen varmuuskopio kanavan viesteistä")
    @app_commands.checks.has_permissions(administrator=True)
    async def varmuuskopio(self, interaction: discord.Interaction, maara: int = 100):
        """Luo .txt-tiedoston kanavan viimeisimmistä viesteistä."""
        await interaction.response.defer(ephemeral=True)

        if maara < 1 or maara > 1000:
            return await interaction.followup.send("❌ Voit varmuuskopioida 1-1000 viestiä kerrallaan.")

        kanava = interaction.channel
        loki_teksti = f"VARMUUSKOPIO: {kanava.name}\nPalvelin: {interaction.guild.name}\nLuotu: {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')}\n---\n\n"

        try:
            # Haetaan viestit
            async for message in kanava.history(limit=maara, oldest_first=True):
                aika = message.created_at.strftime("%d.%m.%Y %H:%M:%S")
                # Käsitellään sisältö (teksti tai liitteet)
                sisalto = message.clean_content if message.content else "[Liite/Kuva/Embed]"
                loki_teksti += f"[{aika}] {message.author.display_name} ({message.author.id}): {sisalto}\n"

            # Luodaan tiedosto muistiin (ei tallenneta levylle)
            buffer = io.BytesIO(loki_teksti.encode('utf-8'))
            buffer.seek(0)
            tiedosto = discord.File(fp=buffer, filename=f"varmuuskopio-{kanava.name}-{datetime.date.today()}.txt")

            await interaction.followup.send(
                content=f"✅ Varmuuskopioitu **{maara}** viestiä kanavalta {kanava.mention}.", 
                file=tiedosto
            )

        except Exception as e:
            await interaction.followup.send(f"❌ Virhe varmuuskopion luonnissa: `{e}`")

async def setup(bot):
    # TÄRKEÄÄ: Lisätään uusi luokan nimi
    await bot.add_cog(Varmuuskopio(bot))
