import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime

class Striimit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_loop.start()

    def cog_unload(self):
        self.check_loop.cancel()

    @tasks.loop(minutes=5)
    async def check_loop(self):
        """
        Tähän väliin tulee myöhemmin Twitch/Kick API -kutsu.
        Muista: API-avaimet kannattaa hakea os.getenv("TWITCH_CLIENT_ID") jne.
        """
        pass

    # --- YLEISET ASETUKSET ---
    @app_commands.command(name="striimi_kanava", description="📍 Aseta kanava, jonne striimi-ilmoitukset tulevat")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_notify_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id}, 
            {"$set": {"striimi_ilmoitus_kanava": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Striimi-ilmoitukset ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="massatwitch", description="📢 Ilmoita manuaalisesti striimistä kaikille")
    async def massatwitch(self, interaction: discord.Interaction, kanava_nimi: str):
        url = f"https://twitch.tv/{kanava_nimi.lower()}"
        await interaction.response.send_message(f"📢 **STRIIMI ON PÄÄLLÄ!** \nKaikki katsomaan: {url}")

    # --- TWITCH RYHMÄ ---
    twitch_group = app_commands.Group(name="twitch", description="Twitch-seurannan hallinta")

    @twitch_group.command(name="lisaa", description="➕ Lisää uusi Twitch-striimaaja seurantaan")
    async def twitch_add(self, interaction: discord.Interaction, nimi: str):
        # Tallennetaan seuranta palvelinkohtaisesti
        await self.bot.db["twitch_follows"].update_one(
            {"guild_id": interaction.guild_id, "twitch_name": nimi.lower()}, 
            {"$set": {
                "twitch_name": nimi.lower(),
                "lisatty_pvm": datetime.datetime.utcnow()
            }}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty Twitch-seurantaan: **{nimi}**")

    @twitch_group.command(name="lista", description="📜 Näytä kaikki tämän palvelimen seurattavat Twitch-kanavat")
    async def twitch_list(self, interaction: discord.Interaction):
        cursor = self.bot.db["twitch_follows"].find({"guild_id": interaction.guild_id})
        follows = await cursor.to_list(length=100)
        
        if not follows:
            return await interaction.response.send_message("❌ Tällä palvelimella ei ole vielä seurattavia kanavia.", ephemeral=True)
        
        lista = "\n".join([f"• [{f['twitch_name']}](https://twitch.tv/{f['twitch_name']})" for f in follows])
        embed = discord.Embed(
            title="🟣 Seurattavat Twitch-kanavat", 
            description=lista, 
            color=0x6441a5
        )
        await interaction.response.send_message(embed=embed)

    @twitch_group.command(name="poista", description="🗑️ Poista striimaaja seurannasta")
    async def twitch_remove(self, interaction: discord.Interaction, nimi: str):
        result = await self.bot.db["twitch_follows"].delete_one(
            {"guild_id": interaction.guild_id, "twitch_name": nimi.lower()}
        )
        if result.deleted_count > 0:
            await interaction.response.send_message(f"✅ Poistettu seurannasta: **{nimi}**")
        else:
            await interaction.response.send_message(f"⚠️ Striimaajaa **{nimi}** ei löytynyt listalta.", ephemeral=True)

    @twitch_group.command(name="testi", description="🧪 Testaa striimi-ilmoituksen ulkoasua")
    async def twitch_test(self, interaction: discord.Interaction, nimi: str):
        # Haetaan asetettu kanava
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild_id})
        ch_id = conf.get("striimi_ilmoitus_kanava") if conf else None
        target_ch = f"<#{ch_id}>" if ch_id else "Ei asetettu"

        embed = discord.Embed(
            title=f"🟣 {nimi} on livenä!",
            url=f"https://twitch.tv/{nimi.lower()}",
            description=f"Käy tsekkaamassa meno ja liity chattiin!",
            color=0x6441a5,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Peli", value="Pelikategorian Nimi 🎮", inline=True)
        embed.add_field(name="Katsojat", value="1337 👥", inline=True)
        embed.set_image(url="https://static-cdn.jtvnw.net/ttv-static/404_preview-1280x720.jpg")
        embed.set_footer(text="TeräsBot Striimivahti")

        await interaction.response.send_message(
            f"🧪 **Testi-ilmoitus.** \nKohdekanava: {target_ch}", 
            embed=embed
        )

    # --- KICK RYHMÄ ---
    kick_group = app_commands.Group(name="kick", description="Kick-seurannan hallinta")

    @kick_group.command(name="lisaa", description="➕ Lisää Kick-striimaaja seurantaan")
    async def kick_add(self, interaction: discord.Interaction, nimi: str):
        await self.bot.db["kick_follows"].update_one(
            {"guild_id": interaction.guild_id, "kick_name": nimi.lower()}, 
            {"$set": {"kick_name": nimi.lower()}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lisätty Kick-seurantaan: **{nimi}**")

    @kick_group.command(name="lista", description="📜 Näytä seurattavat Kick-kanavat")
    async def kick_list(self, interaction: discord.Interaction):
        cursor = self.bot.db["kick_follows"].find({"guild_id": interaction.guild_id})
        follows = await cursor.to_list(length=100)
        
        if not follows:
            return await interaction.response.send_message("❌ Kick-seurantalista on tyhjä.", ephemeral=True)
        
        lista = "\n".join([f"• [{f['kick_name']}](https://kick.com/{f['kick_name']})" for f in follows])
        embed = discord.Embed(title="🟢 Seurattavat Kick-kanavat", description=lista, color=0x53fc18)
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Striimit(bot))
