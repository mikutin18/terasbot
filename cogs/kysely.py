´import discord
from discord.ext import commands
from discord import app_commands

class Kysely(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysely", description="📊 Luo tyylikäs äänestys yhteisölle")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def kysely(self, interaction: discord.Interaction, kysymys: str, vaihtoehdot: str = None):
        # Lasketaan vaihtoehdot ennen deferiä, jotta voimme päättää virheilmoituksesta
        v_lista = []
        if vaihtoehdot:
            v_lista = [v.strip() for v in vaihtoehdot.split(',')]
            if len(v_lista) > 10:
                return await interaction.response.send_message("❌ Voit laittaa enintään 10 vaihtoehtoa! (Erota ne pilkulla)", ephemeral=True)

        # Nyt voidaan deferata turvallisesti
        await interaction.response.defer()

        embed = discord.Embed(
            title="📊 Yhteisön Kysely!",
            description=f"**{kysymys}**\n\n",
            color=discord.Color.gold()
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.set_footer(text="TeräsBot Kyselykone • Reagoi alle!")

        if not vaihtoehdot:
            embed.description += "👍 = Kyllä\n\n👎 = Ei\n\n🤷 = En osaa sanoa"
            msg = await interaction.followup.send(embed=embed)
            await msg.add_reaction("👍")
            await msg.add_reaction("👎")
            await msg.add_reaction("🤷")
            
        else:
            emojit = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
            teksti = ""
            for i, v in enumerate(v_lista):
                teksti += f"{emojit[i]} **{v}**\n\n"
            
            embed.description += teksti
            msg = await interaction.followup.send(embed=embed)
            
            # Lisätään reaktiot
            for i in range(len(v_lista)):
                await msg.add_reaction(emojit[i])

async def setup(bot):
    await bot.add_cog(Kysely(bot))
