import discord
from discord.ext import commands
from discord import app_commands

class Kysely(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysely", description="📊 Luo tyylikäs äänestys yhteisölle")
    @app_commands.checks.has_permissions(manage_messages=True) # Vain modet/adminit voivat luoda virallisia kyselyitä
    async def kysely(self, interaction: discord.Interaction, kysymys: str, vaihtoehdot: str = None):
        # Laitetaan viesti heti "lataamaan", jotta botti ehtii lisätä reaktiot rauhassa
        await interaction.response.defer()

        embed = discord.Embed(
            title="📊 Yhteisön Kysely!",
            description=f"**{kysymys}**\n\n",
            color=discord.Color.gold()
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.set_footer(text="TeräsBot Kyselykone • Reagoi alle!")

        # Jos vaihtoehtoja ei annettu, tehdään perus Kyllä / Ei / Ehkä -kysely
        if not vaihtoehdot:
            embed.description += "👍 = Kyllä\n\n👎 = Ei\n\n🤷 = En osaa sanoa"
            msg = await interaction.followup.send(embed=embed)
            await msg.add_reaction("👍")
            await msg.add_reaction("👎")
            await msg.add_reaction("🤷")
            
        # Jos annettiin vaihtoehtoja (esim. eroteltu pilkulla)
        else:
            emojit = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
            vaihtoehdot_lista = [v.strip() for v in vaihtoehdot.split(',')]
            
            if len(vaihtoehdot_lista) > 10:
                return await interaction.followup.send("❌ Voit laittaa enintään 10 vaihtoehtoa! (Erota ne pilkulla)", ephemeral=True)

            teksti = ""
            for i, v in enumerate(vaihtoehdot_lista):
                teksti += f"{emojit[i]} **{v}**\n\n"
            
            embed.description += teksti
            msg = await interaction.followup.send(embed=embed)
            
            # Lisätään numeroreaktiot vastaamaan vaihtoehtojen määrää
            for i in range(len(vaihtoehdot_lista)):
                await msg.add_reaction(emojit[i])

async def setup(bot):
    await bot.add_cog(Kysely(bot))