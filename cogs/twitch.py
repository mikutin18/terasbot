import discord
from discord import app_commands
from discord.ext import commands, tasks

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_twitch.start()

    @app_commands.command(name="twitch_lisaa", description="💜 Lisää Twitch-kanava seurantaan")
    async def add_twitch(self, interaction: discord.Interaction, tunnus: str):
        col = self.bot.db["twitch_users"]
        tunnus = tunnus.lower()
        await col.update_one(
            {"guild_id": interaction.guild.id, "twitch_name": tunnus},
            {"$set": {"last_status": "offline"}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty **{tunnus}** seurantaan!", ephemeral=True)

    @app_commands.command(name="twitch_poista", description="❌ Poista Twitch-kanava seurannasta")
    async def remove_twitch(self, interaction: discord.Interaction, tunnus: str):
        col = self.bot.db["twitch_users"]
        await col.delete_one({"guild_id": interaction.guild.id, "twitch_name": tunnus.lower()})
        await interaction.response.send_message(f"🗑️ Poistettu **{tunnus}** seurannasta.", ephemeral=True)

    @app_commands.command(name="twitch_lista", description="📜 Näytä kaikki seuratut Twitch-kanavat")
    async def list_twitch(self, interaction: discord.Interaction):
        col = self.bot.db["twitch_users"]
        users = await col.find({"guild_id": interaction.guild.id}).to_list(length=100)
        if not users: return await interaction.response.send_message("Ei seurattavia kanavia.")
        lista = "\n".join([f"• {u['twitch_name']}" for u in users])
        await interaction.response.send_message(f"**Seurattavat Twitch-kanavat:**\n{lista}", ephemeral=True)

    @tasks.loop(minutes=2)
    async def check_twitch(self):
        # Tähän tulee varsinainen Twitch API -tarkistuslogiikka
        pass

async def setup(bot):
    await bot.add_cog(Twitch(bot))
