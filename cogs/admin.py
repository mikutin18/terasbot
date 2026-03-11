import discord
from discord import app_commands
from discord.ext import commands
import sys
import os
import datetime

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # ⚠️ LAITA TÄHÄN OMA KÄYTTÄJÄ-ID
        self.owner_id = 398595888953557002

    # --- APUFUNKTIO OIKEUKSILLE ---
    def is_owner(self, interaction: discord.Interaction):
        return interaction.user.id == self.owner_id

    # --- 1. JÄRJESTELMÄ JA SYNKRONOINTI ---

    @app_commands.command(name="ping", description="🏓 Tarkista botin yhteysviive")
    async def ping(self, interaction: discord.Interaction):
        viive = round(self.bot.latency * 1000)
        await interaction.response.send_message(f"🏓 Pong! Viive: **{viive}ms**", ephemeral=True)

    @app_commands.command(name="reboot", description="🔌 Käynnistä botti uudelleen (Railway restart)")
    async def reboot(self, interaction: discord.Interaction):
        if not self.is_owner(interaction):
            return await interaction.response.send_message("❌ Vain kehittäjä voi tehdä tämän.", ephemeral=True)
        await interaction.response.send_message("🚀 TeräsBot käynnistyy uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="force_sync", description="🔄 Pakota kaikkien komentojen päivitys Discordiin")
    async def force_sync(self, interaction: discord.Interaction):
        if not self.is_owner(interaction): return
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synkronoitu {len(synced)} komentoa globaalisti!")

    # --- 2. MODUULIEN HALLINTA (RELOAD) ---

    @app_commands.command(name="reload", description="🔄 Päivitä moduuli lennosta (esim. 'viihde')")
    @app_commands.describe(moduuli="Tiedoston nimi ilman .py päätettä")
    async def reload(self, interaction: discord.Interaction, moduuli: str):
        if not self.is_owner(interaction): return
        try:
            await self.bot.reload_extension(f"cogs.{moduuli}")
            await interaction.response.send_message(f"✅ Moduuli `{moduuli}` ladattu uudelleen onnistuneesti!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe ladattaessa moduulia: `{e}`", ephemeral=True)

    # --- 3. PALVELINTEN HALLINTA ---

    @app_commands.command(name="palvelimet", description="📜 Listaa kaikki palvelimet, joilla botti on")
    async def palvelimet(self, interaction: discord.Interaction):
        if not self.is_owner(interaction): return
        
        guilds = sorted(self.bot.guilds, key=lambda g: g.member_count, reverse=True)
        lista = "\n".join([f"🔹 **{g.name}** (`{g.id}`) - {g.member_count} jäsentä" for g in guilds])
        
        embed = discord.Embed(title="📊 Botin palvelimet", description=lista[:4000], color=0x3498db)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="poistu_palvelimelta", description="🚪 Pakota botti poistumaan tietyltä palvelimelta")
    async def leave_guild(self, interaction: discord.Interaction, guild_id: str):
        if not self.is_owner(interaction): return
        guild = self.bot.get_guild(int(guild_id))
        if guild:
            await guild.leave()
            await interaction.response.send_message(f"✅ Poistuttu palvelimelta: {guild.name}", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Palvelinta ei löytynyt ID:llä.", ephemeral=True)

    # --- 4. VIESTINTÄ ---

    @app_commands.command(name="kuulutus", description="📢 Lähetä viesti kaikkien palvelimien yleiselle kanavalle")
    async def kuulutus(self, interaction: discord.Interaction, viesti: str):
        if not self.is_owner(interaction): return
        await interaction.response.send_message("Lähetetään kuulutusta...", ephemeral=True)
        
        onnistui = 0
        for guild in self.bot.guilds:
            target = guild.system_channel or next((c for c in guild.text_channels if c.permissions_for(guild.me).send_messages), None)
            if target:
                try:
                    embed = discord.Embed(title="📢 Tärkeä tiedote TeräsBot-kehittäjältä", description=viesti, color=0xff0000)
                    embed.set_footer(text="Tämä on automaattinen järjestelmäviesti.")
                    await target.send(embed=embed)
                    onnistui += 1
                except: continue
        await interaction.followup.send(f"✅ Viesti lähetetty perille {onnistui} palvelimelle.")

    # --- 5. TILASTOT ---

    @app_commands.command(name="statsit", description="📈 Tarkemmat tekniset tiedot")
    async def statsit(self, interaction: discord.Interaction):
        if not self.is_owner(interaction): return
        
        uptime = "Toiminnassa" # Tähän voi myöhemmin lisätä tarkan ajan
        embed = discord.Embed(title="🚀 TeräsBot Tila", color=0x2ecc71)
        embed.add_field(name="Viive", value=f"{round(self.bot.latency * 1000)}ms")
        embed.add_field(name="Palvelimet", value=str(len(self.bot.guilds)))
        embed.add_field(name="Käyttäjät", value=str(sum(g.member_count for g in self.bot.guilds)))
        embed.add_field(name="Kirjasto", value=f"discord.py {discord.__version__}")
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
