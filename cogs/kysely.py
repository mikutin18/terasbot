import discord
from discord.ext import commands
from discord import app_commands
import datetime

class Kysely(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysely", description="📊 Luo äänestys kanavalle")
    @app_commands.describe(
        kysymys="Mitä haluat kysyä?", 
        vaihtoehdot="Erota vaihtoehdot pilkulla (esim. Kyllä, Ei, Ehkä). Jätä tyhjäksi Kyllä/Ei-äänestystä varten."
    )
    @app_commands.checks.has_permissions(manage_messages=True)
    async def kysely(self, interaction: discord.Interaction, kysymys: str, vaihtoehdot: str = None):
        """
        Luo äänestyksen. Tukee max 10 vaihtoehtoa.
        """
        v_lista = []
        if vaihtoehdot:
            # Siivotaan lista ja poistetaan tyhjät
            v_lista = [v.strip() for v in vaihtoehdot.split(',') if v.strip()]
            
            if len(v_lista) > 10:
                return await interaction.response.send_message("❌ Voit antaa enintään 10 vaihtoehtoa!", ephemeral=True)
            if len(v_lista) < 2:
                return await interaction.response.send_message("❌ Anna vähintään kaksi vaihtoehtoa pilkulla erotettuna!", ephemeral=True)

        # Viivästetään vastausta, koska reaktioiden lisääminen vie aikaa
        await interaction.response.defer()
        
        embed = discord.Embed(
            title="📊 Äänestys", 
            description=f"## {kysymys}\n\n", 
            color=0xFFAA00, # Kultainen teema
            timestamp=datetime.datetime.now()
        )
        
        # Käytetään botin display_avataria (varmempi kuin pelkkä avatar)
        if self.bot.user.display_avatar:
            embed.set_thumbnail(url=self.bot.user.display_avatar.url)
            
        embed.set_footer(
            text=f"Kyselyn aloitti: {interaction.user.display_name}", 
            icon_url=interaction.user.display_avatar.url
        )
        
        # TAPAHTUMA A: Yksinkertainen Kyllä/Ei
        if not vaihtoehdot:
            embed.description += "👍 = Kyllä\n\n👎 = Ei"
            msg = await interaction.followup.send(embed=embed)
            await msg.add_reaction("👍")
            await msg.add_reaction("👎")
            
        # TAPAHTUMA B: Monivalinta
        else:
            emojit = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
            desc_teksti = ""
            for i, v in enumerate(v_lista):
                # Varmistetaan ettei vaihtoehto ole liian pitkä (max 100 merkkiä per rivi)
                siivottu_v = (v[:97] + '..') if len(v) > 100 else v
                desc_teksti += f"{emojit[i]} **{siivottu_v}**\n"
            
            embed.description += desc_teksti
            msg = await interaction.followup.send(embed=embed)
            
            # Lisätään reaktiot yksi kerrallaan
            for i in range(len(v_lista)):
                try:
                    await msg.add_reaction(emojit[i])
                except discord.HTTPException:
                    break # Keskeytetään jos tulee API-virhe

async def setup(bot):
    await bot.add_cog(Kysely(bot))
