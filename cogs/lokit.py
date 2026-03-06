import discord
from discord.ext import commands

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot: return
        # Tähän logiikka, joka lähettää tiedon lokikanavalle
        print(f"Viesti poistettu: {message.content}")

async def setup(bot):
    await bot.add_cog(Lokit(bot))
