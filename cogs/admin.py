import discord
from discord import app_commands
from discord.ext import commands
import psutil
import time
import datetime
import sys

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()
        self.owner_id = 398595888953557002

    # --- APUFUNKTIO TARKISTUKSEEN ---
    def is_owner(self, interaction: discord.Interaction):
        return interaction.user.id == self.owner_id

    # --- RESTART KOMENTO (KORJATTU) ---
    @app_commands.command(name="restart", description="🔄 Käynnistä botti uudelleen")
    async def restart(self, interaction: discord.Interaction):
        if not self.is_owner(interaction):
            return await interaction.response.send_message("❌ Vain Teräsmies voi tehdä tämän.", ephemeral=True)
            
        await interaction.response.send_message("🔄 Käynnistetään uudelleen... Olen hetken pois linjoilta.", ephemeral=True)
        
        # TÄSSÄ KORJAUS: 'is not None'
        if self.bot.db is not None:
            try:
                await self.bot.db.restart_info.update_one(
                    {"_id": "last_restart"},
                    {"$set": {"channel_id": interaction.channel_id, "status": "restarting"}},
                    upsert=True
                )
            except Exception as e:
                print(f"⚠️ Virhe restart-tietojen tallennuksessa: {e}")
        
        # Suljetaan prosessi
        sys.exit()

    # --- MODUULIEN HALLINTA ---
    @app_commands.command(name="reload", description="🔄 Päivitä moduuli lennosta")
    async def reload(self, interaction: discord.Interaction, moduuli: str):
        if not self.is_owner(interaction): return
        
        try:
            await self.bot.reload_extension(f"cogs.{moduuli}")
            await interaction.response.send_message(f"✅ Moduuli `{moduuli}` päivitetty!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: `{e}`", ephemeral=True)

    # --- GLOBAALI TIEDOTUS ---
    @app_commands.command(name="broadcast", description="📢 Lähetä viesti kaikille palvelimille")
    async def broadcast(self, interaction: discord.Interaction, viesti: str):
        if not self.is_owner(interaction): return
        
        await interaction.response.defer(ephemeral=True)
        lahetetty = 0
        embed = discord.Embed(title="📢 Ilmoitus", description=viesti, color=0xffd700)
        
        for guild in self.bot.guilds:
            try:
                target = guild.system_channel or next((x for x in guild.text_channels if x.permissions_for(guild.me).send_messages), None)
                if target:
                    await target.send(embed=embed)
                    lahetetty += 1
            except:
                continue
        
        await interaction.followup.send(f"✅ Viesti lähetetty {lahetetty} palvelimelle.", ephemeral=True)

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
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # --- SYNC KOMENTO ---
    @app_commands.command(name="sync", description="🔄 Synkronoi komennot")
    async def sync_cmd(self, interaction: discord.Interaction):
        if not self.is_owner(interaction): return
        await interaction.response.defer(ephemeral=True)
        await self.bot.tree.sync()
        await interaction.followup.send("✅ Komennot synkronoitu!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
