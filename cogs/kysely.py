import discord
from discord.ext import commands
from discord import app_commands

class Kysely(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kysely", description="📊 Luo äänestys")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def kysely(self, interaction: discord.Interaction, kysymys: str, vaihtoehdot: str = None):
        v_lista = []
        if vaihtoehdot:
            v_lista = [v.strip() for v in vaihtoehdot.split(',')]
            if len(v_lista) > 10:
                return await interaction.response.send_message("❌ Max 10 vaihtoehtoa!", ephemeral=True)

        await interaction.response.defer()
        embed = discord.Embed(title="📊 Kysely", description=f"**{kysymys}**\n\n", color=discord.Color.gold())
        
        if not vaihtoehdot:
            embed.description += "👍 = Kyllä | 👎 = Ei"
            msg = await interaction.followup.send(embed=embed)
            await msg.add_reaction("👍")
            await msg.add_reaction("👎")
        else:
            emojit = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
            for i, v in enumerate(v_lista):
                embed.description += f"{emojit[i]} {v}\n"
            msg = await interaction.followup.send(embed=embed)
            for i in range(len(v_lista)):
                await msg.add_reaction(emojit[i])

async def setup(bot):
    await bot.add_cog(Kysely(bot))
