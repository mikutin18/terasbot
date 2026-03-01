import discord
from discord.ext import commands
from discord import app_commands
import asyncio

# --- TIKETIN SISÄLLÄ OLEVAT NAPIT ---
class TikettiHallinta(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti", style=discord.ButtonStyle.danger, custom_id="close_ticket_now", emoji="🔒")
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("🔒 Tiketti suljetaan 5 sekunnin kuluttua...", ephemeral=False)
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete()
        except discord.Forbidden:
            await interaction.followup.send("❌ Minulla ei ole oikeuksia poistaa tätä kanavaa!", ephemeral=True)

# --- ALKUPERÄINEN TIKETIN AVAUSNAPPI ---
class TikettiAvaus(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Avaa Tiketti", style=discord.ButtonStyle.primary, custom_id="open_ticket_pysyva", emoji="📩")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        
        # Tarkistetaan onko käyttäjällä jo tiketti auki (estää spämmin)
        existing = discord.utils.get(guild.text_channels, name=f"tiketti-{user.name.lower()}")
        if existing:
            return await interaction.response.send_message(f"❌ Sinulla on jo avoin tiketti: {existing.mention}", ephemeral=True)

        await interaction.response.defer(ephemeral=True)

        # Oikeudet: Vain käyttäjä, ylläpito ja botti näkevät kanavan
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
        }

        try:
            # Luodaan kanava
            channel = await guild.create_text_channel(
                name=f"tiketti-{user.name}",
                overwrites=overwrites,
                reason=f"Tiketti käyttäjälle {user.name}"
            )
            
            embed = discord.Embed(
                title="🎫 Tiketti Avattu",
                description=f"Moi {user.mention}! Kerro asiasi tässä, niin ylläpito vastaa mahdollisimman pian.\n\nVoit sulkea tiketin alla olevasta napista.",
                color=discord.Color.blue()
            )
            embed.set_footer(text=f"Käyttäjä-ID: {user.id}")
            
            # Lähetetään tervetuloviesti ja sulkunappi kanavalle
            await channel.send(embed=embed, view=TikettiHallinta())
            await interaction.followup.send(f"✅ Tiketti luotu: {channel.mention}")
            
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe tiketin luonnissa: {e}")

# --- PÄÄMODUULI ---
class Tiketti(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="aseta_tikettipiste", description="📍 Luo viesti, josta voi avata tikettejä")
    @app_commands.checks.has_permissions(administrator=True)
    async def ticket_setup(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="Asiakaspalvelu & Tuki",
            description=(
                "Tarvitsetko apua tai haluatko ilmoittaa jostain?\n\n"
                "1️⃣ Paina alla olevaa **Avaa Tiketti** -nappia.\n"
                "2️⃣ Sinulle luodaan yksityinen kanava.\n"
                "3️⃣ Kirjoita asiasi kanavalle."
            ),
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        
        await interaction.channel.send(embed=embed, view=TikettiAvaus())
        await interaction.response.send_message("✅ Tikettipiste luotu!", ephemeral=True)

    @app_commands.command(name="sulje_tiketti", description="🔒 Sulkee nykyisen tiketin")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def close_ticket_cmd(self, interaction: discord.Interaction):
        if not interaction.channel.name.startswith("tiketti-"):
            return await interaction.response.send_message("❌ Tämä ei ole tiketti-kanava.", ephemeral=True)

        await interaction.response.send_message("🔒 Tiketti suljetaan 5 sekunnin kuluttua...")
        await asyncio.sleep(5)
        await interaction.channel.delete()

    # Virhekäsittely oikeuksille
    @ticket_setup.error
    @close_ticket_cmd.error
    async def ticket_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message("❌ Sinulla ei ole oikeuksia käyttää tätä komentoa!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Tiketti(bot))
