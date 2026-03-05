import discord
from discord import app_commands
from discord.ext import commands, tasks

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Tähän tulisi Twitch API -tarkistuslooppi tarvittaessa

    @app_commands.command(name="twitch_lista", description="📜 Näytä kaikki seurattavat Twitch-kanavat")
    async def twitch_list(self, interaction: discord.Interaction):
        # Haetaan kaikki tämän palvelimen seurattavat käyttäjät samasta paikasta kuin massatwitch tallentaa
        cursor = self.bot.db.twitch_users.find({"guild_id": interaction.guild.id})
        users = await cursor.to_list(length=100)
        
        if not users:
            return await interaction.response.send_message("📜 Seurattavat kanavat: **(Lista tyhjä)**", ephemeral=True)
        
        # Luodaan lista nimistä
        lista_teksti = "\n".join([f"• {u['twitch_name']}" for u in users])
        
        embed = discord.Embed(
            title="💜 Seurattavat Twitch-kanavat",
            description=f"Tässä on lista kanavista, joita botti seuraa:\n\n{lista_teksti}",
            color=0x6441a5
        )
        embed.set_footer(text=f"Yhteensä {len(users)} kanavaa")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="twitch_lisaa", description="➕ Lisää uusi Twitch-kanava seurantaan")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db.twitch_users.update_one(
            {"guild_id": interaction.guild.id, "twitch_name": nimi.lower()},
            {"$set": {"added_by": interaction.user.id, "type": "manual"}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Twitch-kanava **{nimi}** lisätty seurantaan!")

    @app_commands.command(name="twitch_poista", description="➖ Poista Twitch-kanava seurannasta")
    async def twitch_remove(self, interaction: discord.Interaction, nimi: str):
        result = await self.bot.db.twitch_users.delete_one(
            {"guild_id": interaction.guild.id, "twitch_name": nimi.lower()}
        )
        if result.deleted_count > 0:
            await interaction.response.send_message(f"🗑️ Kanava **{nimi}** poistettu seurannasta.")
        else:
            await interaction.response.send_message(f"❌ Kanavaa **{nimi}** ei löytynyt listalta.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Twitch(bot))
