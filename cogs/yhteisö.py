import discord
from discord.ext import commands
from discord import app_commands
import random

class Yhteiso(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Lista esimerkkikysymyksille
        self.kysymykset = [
            "Mikä on paras peli mitä olet ikinä pelannut?",
            "Jos voisit matkustaa mihin tahansa, minne menisit?",
            "Mikä on lempiruokasi?",
            "Pizzassa ananas: Kyllä vai Ei?",
            "Mikä on paras tapa viettää viikonloppua?",
            "Jos voittaisit miljoonan, mitä ostaisit ensimmäisenä?",
            "Mikä on hienoin paikka, jossa olet käynyt?",
            "Kissa vai koira?"
        ]

    @app_commands.command(name="ehdota", description="💡 Lähetä ehdotus yhteisölle")
    @app_commands.describe(ehdotus="Mitä haluaisit ehdottaa?")
    async def ehdota(self, interaction: discord.Interaction, ehdotus: str):
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        channel_id = conf.get("suggest_channel_id") if conf else None
        
        if not channel_id:
            return await interaction.response.send_message("❌ Ehdotuskanavaa ei ole asetettu! Admin voi asettaa sen `/aseta_ehdotuskanava`.", ephemeral=True)

        kanava = interaction.guild.get_channel(int(channel_id))
        if not kanava:
            return await interaction.response.send_message("❌ Ehdotuskanavaa ei löydy. Tarkista asetukset!", ephemeral=True)

        embed = discord.Embed(title="💡 Uusi ehdotus!", description=ehdotus, color=discord.Color.gold())
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.set_footer(text="Anna äänesi reaktioilla!")
        
        try:
            msg = await kanava.send(embed=embed)
            await msg.add_reaction("👍")
            await msg.add_reaction("👎")
            await interaction.response.send_message("✅ Ehdotus lähetetty!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Viestin lähetys epäonnistui: {e}", ephemeral=True)

    @app_commands.command(name="kysy_nyt", description="❓ Lähetä satunnainen kysymys heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def kysy_nyt(self, interaction: discord.Interaction):
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        channel_id = conf.get("question_channel_id") if conf else None
        
        if not channel_id:
            return await interaction.response.send_message("❌ Kysymyskanavaa ei ole asetettu! Admin voi asettaa sen `/aseta_kysymyskanava`.", ephemeral=True)

        kanava = interaction.guild.get_channel(int(channel_id))
        if not kanava:
            return await interaction.response.send_message("❌ Kysymyskanavaa ei löydy.", ephemeral=True)

        kysymys = random.choice(self.kysymykset)
        
        embed = discord.Embed(
            title="❓ Päivän Kysymys",
            description=f"**{kysymys}**",
            color=discord.Color.blue()
        )
        embed.set_footer(text="Vastaa alle ja keskustele!")
        
        await kanava.send(embed=embed)
        await interaction.response.send_message("✅ Päivän kysymys lähetetty!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Yhteiso(bot))
