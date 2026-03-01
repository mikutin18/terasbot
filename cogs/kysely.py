import discord
from discord.ext import commands
from discord import app_commands

class Kysely(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysely", description="📊 Luo äänestys")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def kysely(self, interaction: discord.Interaction, kysymys: str, vaihtoehdot: str = None):
        """
        Luo äänestyksen. Vaihtoehdot erotetaan pilkulla (esim. "Kissa, Koira, Marsu").
        Jos vaihtoehtoja ei anneta, käytetään Kyllä/Ei -reaktioita.
        """
        v_lista = []
        if vaihtoehdot:
            # Poistetaan tyhjät välit ja mahdolliset tyhjät kohdat (esim. kaksi pilkkua peräkkäin)
            v_lista = [v.strip() for v in vaihtoehdot.split(',') if v.strip()]
            
            if len(v_lista) > 10:
                return await interaction.response.send_message("❌ Voit antaa enintään 10 vaihtoehtoa!", ephemeral=True)
            if len(v_lista) < 2:
                return await interaction.response.send_message("❌ Anna vähintään kaksi vaihtoehtoa pilkulla erotettuna!", ephemeral=True)

        # Viivästetään vastausta, koska reaktioiden lisääminen voi viedä hetken
        await interaction.response.defer()
        
        embed = discord.Embed(
            title="📊 Kysely", 
            description=f"### {kysymys}\n\n", 
            color=discord.Color.gold()
        )
        embed.set_footer(text=f"Kyselyn aloitti: {interaction.user.display_name}", icon_url=interaction.user.display_avatar.url)
        
        # TAPAHTUMA A: Yksinkertainen Kyllä/Ei -äänestys
        if not vaihtoehdot:
            embed.description += "👍 = Kyllä\n👎 = Ei"
            msg = await interaction.followup.send(embed=embed)
            await msg.add_reaction("👍")
            await msg.add_reaction("👎")
            
        # TAPAHTUMA B: Monivalinta-äänestys
        else:
            emojit = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
            desc_teksti = ""
            for i, v in enumerate(v_lista):
                desc_teksti += f"{emojit[i]} {v}\n"
            
            embed.description += desc_teksti
            msg = await interaction.followup.send(embed=embed)
            
            # Lisätään tarvittava määrä reaktioita
            for i in range(len(v_lista)):
                await msg.add_reaction(emojit[i])

async def setup(bot):
    await bot.add_cog(Kysely(bot))
