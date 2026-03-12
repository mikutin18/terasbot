import discord
from discord import app_commands
from discord.ext import commands
import psutil
import time
import datetime

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()
        self.owner_id = 398595888953557002 # Sinun ID

    # --- APUFUNKTIO TARKISTUKSEEN ---
    def is_owner(self, interaction: discord.Interaction):
        return interaction.user.id == self.owner_id

    # --- MODUULIEN HALLINTA (RELOAD) ---
    @app_commands.command(name="reload", description="🔄 Päivitä moduuli lennosta")
    async def reload(self, interaction: discord.Interaction, moduuli: str):
        if not self.is_owner(interaction):
            return await interaction.response.send_message("❌ Vain Teräsmies voi tehdä tämän.", ephemeral=True)
        
        try:
            await self.bot.reload_extension(f"cogs.{moduuli}")
            await interaction.response.send_message(f"✅ Moduuli `{moduuli}` päivitetty!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: `{e}`", ephemeral=True)

    # --- GLOBAALI TIEDOTUS (BROADCAST) ---
    @app_commands.command(name="broadcast", description="📢 Lähetä viesti kaikille palvelimille")
    async def broadcast(self, interaction: discord.Interaction, viesti: str):
        if not self.is_owner(interaction):
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        
        await interaction.response.defer(ephemeral=True)
        lahetetty = 0
        virheet = 0

        embed = discord.Embed(
            title="📢 Järjestelmäilmoitus",
            description=viesti,
            color=0xffd700,
            timestamp=discord.utils.utcnow()
        )
        embed.set_footer(text="TeräsBot Kehitystiimi")

        for guild in self.bot.guilds:
            try:
                # Yritetään lähettää järjestelmäkanavalle tai ensimmäiselle tekstikanavalle
                target = guild.system_channel or next((x for x in guild.text_channels if x.permissions_for(guild.me).send_messages), None)
                if target:
                    await target.send(embed=embed)
                    lahetetty += 1
            except:
                virheet += 1
        
        await interaction.followup.send(f"✅ Viesti lähetetty {lahetetty} palvelimelle. (Virheitä: {virheet})", ephemeral=True)

    # --- PALVELINLISTAUS ---
    @app_commands.command(name="servulista", description="📋 Listaa palvelimet joilla botti on")
    async def servulista(self, interaction: discord.Interaction):
        if not self.is_owner(interaction): return
        
        lista = ""
        for guild in self.bot.guilds:
            lista += f"• **{guild.name}** ({guild.id}) - Jäseniä: {guild.member_count}\n"
        
        if len(lista) > 2000: # Discord-viestin maksimipituus
            lista = lista[:1900] + "...ja muita."

        embed = discord.Embed(title="🌍 Palvelinlista", description=lista, color=0x34495e)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # --- BLACKLIST JÄRJESTELMÄ ---
    @app_commands.command(name="blacklist", description="🚫 Estä käyttäjä botin käytöstä")
    async def blacklist(self, interaction: discord.Interaction, kayttaja: discord.User, syy: str = "Ei määritetty"):
        if not self.is_owner(interaction): return
        
        if not self.bot.db:
            return await interaction.response.send_message("❌ Tietokantayhteyttä ei löytynyt.", ephemeral=True)

        await self.bot.db.blacklist.update_one(
            {"user_id": kayttaja.id},
            {"$set": {"syy": syy, "pvm": datetime.datetime.now()}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Käyttäjä {kayttaja.mention} on nyt estetty. Syy: {syy}", ephemeral=True)

    # --- DIAGNOSTIIKKA ---
    @app_commands.command(name="stats", description="📊 Botin tekniset tiedot")
    async def stats(self, interaction: discord.Interaction):
        if not self.is_owner(interaction): return
        
        uptime = str(datetime.timedelta(seconds=int(time.time() - self.start_time)))
        muisti = round(psutil.Process().memory_info().rss / 1024 / 1024, 2)
        
        embed = discord.Embed(title="⚙️ Järjestelmän tila", color=0x34495e)
        embed.add_field(name="🚀 Uptime", value=f"`{uptime}`")
        embed.add_field(name="💾 RAM", value=f"`{muisti} MB`")
        embed.add_field(name="📶 Viive", value=f"`{round(self.bot.latency * 1000)}ms`")
        embed.set_footer(text=f"Kirjautuneena: {self.bot.user}")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
