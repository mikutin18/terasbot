import discord
from discord.ext import commands
from discord import app_commands
import asyncio

# --- Nappi, jolla tiketti suljetaan ---
class TikettiSulje(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti", style=discord.ButtonStyle.danger, custom_id="tiketti_sulje", emoji="🔒")
    async def sulje_tiketti(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("⏳ Tiketti suljetaan ja kanava poistetaan 5 sekunnin kuluttua...")
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete()
        except:
            pass

# --- Nappi, jolla tiketti avataan ---
class TikettiPaneeli(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Avaa tiketti", style=discord.ButtonStyle.primary, custom_id="tiketti_avaa", emoji="📩")
    async def avaa_tiketti(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        kayttaja = interaction.user

        # Tarkistetaan, onko käyttäjällä jo tiketti
        kanavan_nimi = f"tiketti-{kayttaja.name.lower()}"
        olemassa_oleva = discord.utils.get(guild.channels, name=kanavan_nimi)
        if olemassa_oleva:
            return await interaction.response.send_message(f"❌ Sinulla on jo avoin tiketti täällä: {olemassa_oleva.mention}", ephemeral=True)

        # LISÄYS: Etsitään tai luodaan TIKETIT-kategoria
        kategoria = discord.utils.get(guild.categories, name="TIKETIT")
        if kategoria is None:
            # Jos kategoriaa ei löydy, luodaan se (vaatii botille Manage Channels -oikeuden)
            try:
                kategoria = await guild.create_category("TIKETIT")
            except:
                kategoria = None # Jos luonti epäonnistuu, tehdään ilman kategoriaa

        # Määritetään oikeudet
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            kayttaja: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
        }

        # Luodaan kanava kategoriaan
        try:
            uusi_kanava = await guild.create_text_channel(
                name=kanavan_nimi, 
                overwrites=overwrites, 
                category=kategoria, # Kategoria-lisäys tässä
                reason=f"Käyttäjän {kayttaja.name} tiketti"
            )
        except discord.Forbidden:
            return await interaction.response.send_message("❌ Botilla ei ole oikeuksia luoda kanavia!", ephemeral=True)

        await interaction.response.send_message(f"✅ Tiketti luotu: {uusi_kanava.mention}", ephemeral=True)

        embed = discord.Embed(
            title="🎫 Uusi tiketti",
            description=f"Hei {kayttaja.mention}! Kerro asiasi tähän, niin ylläpito vastaa pian. Voit sulkea kanavan alta.",
            color=discord.Color.blue()
        )
        await uusi_kanava.send(content=f"{kayttaja.mention}", embed=embed, view=TikettiSulje())

# --- Itse Cog-moduuli ---
class TikettiCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.bot.add_view(TikettiPaneeli())
        self.bot.add_view(TikettiSulje())

    @app_commands.command(name="aseta_tikettipaneeli", description="Luo tikettien avauspaneeli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tikettipaneeli(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📩 Ota yhteyttä ylläpitoon",
            description="Paina nappia avataksesi yksityisen tiketin.",
            color=discord.Color.dark_theme()
        )
        await interaction.channel.send(embed=embed, view=TikettiPaneeli())
        await interaction.response.send_message("✅ Tikettipaneeli luotu!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(TikettiCog(bot))
