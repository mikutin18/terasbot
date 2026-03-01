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
        # Estetään useat klikkaukset
        button.disabled = True
        await interaction.response.edit_message(view=self)
        
        await interaction.followup.send("⏳ Tiketti suljetaan ja kanava poistetaan 5 sekunnin kuluttua...")
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete()
        except discord.Forbidden:
            await interaction.followup.send("❌ Minulla ei ole oikeuksia poistaa tätä kanavaa!")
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
        kanavan_nimi = f"tiketti-{kayttaja.name.lower()}".replace(" ", "-")
        olemassa_oleva = discord.utils.get(guild.channels, name=kanavan_nimi)
        
        if olemassa_oleva:
            return await interaction.response.send_message(f"❌ Sinulla on jo avoin tiketti täällä: {olemassa_oleva.mention}", ephemeral=True)

        # Etsitään tai luodaan TIKETIT-kategoria
        kategoria = discord.utils.get(guild.categories, name="TIKETIT")
        if kategoria is None:
            try:
                kategoria = await guild.create_category("TIKETIT")
            except discord.Forbidden:
                kategoria = None 

        # Määritetään oikeudet: default_role ei näe, käyttäjä ja botti näkevät.
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            kayttaja: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True, embed_links=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True, manage_messages=True)
        }

        # Luodaan kanava
        try:
            uusi_kanava = await guild.create_text_channel(
                name=kanavan_nimi, 
                overwrites=overwrites, 
                category=kategoria,
                reason=f"Käyttäjän {kayttaja.name} tiketti"
            )
        except discord.Forbidden:
            return await interaction.response.send_message("❌ Botilta puuttuu 'Manage Channels' -oikeus!", ephemeral=True)

        await interaction.response.send_message(f"✅ Tiketti luotu: {uusi_kanava.mention}", ephemeral=True)

        embed = discord.Embed(
            title="🎫 Uusi tiketti",
            description=f"Hei {kayttaja.mention}! Kerro asiasi tähän viestillä.\n\nYlläpito vastaa sinulle heti kun mahdollista. Voit sulkea tiketin alla olevasta napista.",
            color=discord.Color.blue()
        )
        await uusi_kanava.send(content=f"{kayttaja.mention}", embed=embed, view=TikettiSulje())

# --- Itse Cog-moduuli ---
class TikettiCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        # Rekisteröidään näkymät botin käynnistyessä, jotta vanhat napit toimivat
        self.bot.add_view(TikettiPaneeli())
        self.bot.add_view(TikettiSulje())

    @app_commands.command(name="aseta_tikettipaneeli", description="Luo tikettien avauspaneeli")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tikettipaneeli(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📩 Tarvitsetko apua?",
            description="Paina alla olevaa nappia avataksesi yksityisen tiketin ylläpidon kanssa.",
            color=discord.Color.blue()
        )
        embed.set_footer(text="TeräsBot Tikettijärjestelmä")
        
        await interaction.channel.send(embed=embed, view=TikettiPaneeli())
        await interaction.response.send_message("✅ Tikettipaneeli lähetetty tälle kanavalle!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(TikettiCog(bot))
