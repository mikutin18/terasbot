import discord
from discord import app_commands
from discord.ext import commands, tasks

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_loop.start()

    def cog_unload(self):
        self.check_loop.cancel()

    @tasks.loop(minutes=5)
    async def check_loop(self):
        # Tähän tulee myöhemmin varsinainen Twitch API -tarkistus
        pass

    # --- YLEISET ASETUKSET ---
    @app_commands.command(name="striimi_kanava", description="📍 Aseta kanava, jonne striimi-ilmoitukset tulevat")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_notify_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": str(interaction.guild_id)}, 
            {"$set": {"striimi_ilmoitus_kanava": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ilmoituskanava asetettu: {kanava.mention}")

    @app_commands.command(name="massatwitch", description="📢 Ilmoita manuaalisesti striimistä kaikille")
    async def massatwitch(self, interaction: discord.Interaction, kanava_nimi: str):
        await interaction.response.send_message(f"📢 **STRIIMI ON PÄÄLLÄ!** \nKaikki katsomaan: https://twitch.tv/{kanava_nimi}")

    # --- TWITCH RYHMÄ (/twitch lisaa, /twitch lista jne.) ---
    twitch_group = app_commands.Group(name="twitch", description="Twitch-seurannan hallinta")

    @twitch_group.command(name="lisaa", description="➕ Lisää uusi Twitch-striimaaja seurantaan")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["twitch_follows"].update_one(
            {"guild_id": str(interaction.guild_id), "twitch_name": nimi.lower()}, 
            {"$set": {"twitch_name": nimi.lower()}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty seurantaan: **{nimi}**")

    @twitch_group.command(name="lista", description="📜 Näytä kaikki tämän palvelimen seurattavat Twitch-kanavat")
    async def twitch_list(self, interaction: discord.Interaction):
        cursor = self.bot.db["twitch_follows"].find({"guild_id": str(interaction.guild_id)})
        follows = await cursor.to_list(length=100)
        
        if not follows:
            return await interaction.response.send_message("❌ Ei seurattavia kanavia.", ephemeral=True)
        
        lista = "\n".join([f"• {f['twitch_name']}" for f in follows])
        embed = discord.Embed(title="Seurattavat Twitch-kanavat", description=lista, color=0x6441a5)
        await interaction.response.send_message(embed=embed)

    @twitch_group.command(name="tyhjenna", description="🗑️ Poista kaikki seurattavat kanavat")
    @app_commands.checks.has_permissions(administrator=True)
    async def twitch_clear(self, interaction: discord.Interaction):
        await self.bot.db["twitch_follows"].delete_many({"guild_id": str(interaction.guild_id)})
        await interaction.response.send_message("🗑️ Kaikki Twitch-seurannat poistettu tästä palvelimesta.")

    @twitch_group.command(name="testi", description="🧪 Testaa striimi-ilmoituksen ulkoasua")
    async def twitch_test(self, interaction: discord.Interaction, nimi: str):
        embed = discord.Embed(
            title=f"🟣 {nimi} on livenä!",
            url=f"https://twitch.tv/{nimi}",
            color=0x6441a5
        )
        embed.add_field(name="Peli", value="Testipeli 🎮")
        embed.set_image(url="https://static-cdn.jtvnw.net/ttv-static/404_preview-1280x720.jpg")
        await interaction.response.send_message(f"🧪 Testi-ilmoitus striimaajalle: {nimi}", embed=embed)

    # --- KICK RYHMÄ ---
    kick_group = app_commands.Group(name="kick", description="Kick-seurannan hallinta")

    @kick_group.command(name="lista", description="📜 Näytä seurattavat Kick-kanavat")
    async def kick_list(self, interaction: discord.Interaction):
        await interaction.response.send_message("📜 Kick-lista on tällä hetkellä tyhjä.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Striimit(bot))

