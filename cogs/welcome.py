import discord
from discord import app_commands
from discord.ext import commands

# --- ROOLI-PAINIKKEIDEN LOGIIKKA (Pysyvät napit) ---
class RooliPainikkeet(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Ota Jäsen-rooli ✨", style=discord.ButtonStyle.success, custom_id="role_jasen")
    async def jasen_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # MUISTA VAIHTAA JÄSEN-ROOLIN ID TÄHÄN:
        ROOLI_ID = 123456789012345678 
        rooli = interaction.guild.get_role(ROOLI_ID)
        if rooli:
            if rooli in interaction.user.roles:
                await interaction.user.remove_roles(rooli)
                await interaction.response.send_message(f"❌ Poistettu rooli: {rooli.name}", ephemeral=True)
            else:
                await interaction.user.add_roles(rooli)
                await interaction.response.send_message(f"✅ Sinulle on annettu rooli: {rooli.name}", ephemeral=True)

    @discord.ui.button(label="Ota Striimaaja-rooli 🎥", style=discord.ButtonStyle.primary, custom_id="role_striimaaja")
    async def striimaaja_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # MUISTA VAIHTAA STRIIMAAJA-ROOLIN ID TÄHÄN:
        ROOLI_ID = 876543210987654321 
        rooli = interaction.guild.get_role(ROOLI_ID)
        if rooli:
            if rooli in interaction.user.roles:
                await interaction.user.remove_roles(rooli)
                await interaction.response.send_message(f"❌ Poistettu rooli: {rooli.name}", ephemeral=True)
            else:
                await interaction.user.add_roles(rooli)
                await interaction.response.send_message(f"✅ Sinulle on annettu rooli: {rooli.name}", ephemeral=True)

# --- PÄÄLUOKKA ---
class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # TÄMÄ TOIMII AUTOMAATTISESTI KUN JOKU LIITTYY
    @commands.Cog.listener()
    async def on_member_join(self, member):
        # MUISTA VAIHTAA TERVETULOA-KANAVAN ID TÄHÄN:
        KANAVA_ID = 111222333444555666
        channel = member.guild.get_channel(KANAVA_ID)
        if channel:
            embed = self.create_welcome_embed(member)
            await channel.send(embed=embed, view=RooliPainikkeet())

    # TÄMÄ ON TESTIKOMENTOSI, JOKA LÄHETTÄÄ OIKEAN EMBEDIN
    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa tervetuloilmoituksen ulkoasua")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, interaction: discord.Interaction):
        # Luodaan hieno Embed käyttäen sinun tietojasi
        embed = self.create_welcome_embed(interaction.user)
        
        await interaction.response.send_message("🛠️ **Testinäkymä:** Tältä uusi jäsen näkee viestin:", ephemeral=True)
        await interaction.channel.send(embed=embed, view=RooliPainikkeet())

    # APUFUNKTIO EMBEDIN LUOMISEEN (Yhtenäinen ulkoasu)
    def create_welcome_embed(self, user):
        embed = discord.Embed(
            title=f"👋 Tervehdys, {user.display_name}!",
            description=f"Hienoa saada sinut mukaan **{user.guild.name}**-yhteisöön! ✨\n\nNappaa alta itsellesi sopivat roolit.",
            color=0x2d55ff
        )
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.add_field(
            name="TERVETULOA", 
            value=f"{user.mention}\nOlet palvelimen {user.guild.member_count}. jäsen.", 
            inline=False
        )
        embed.set_footer(text="TeräsBot v3.0")
        return embed

async def setup(bot):
    await bot.add_cog(Welcome(bot))
