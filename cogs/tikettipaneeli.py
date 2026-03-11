import discord
from discord import app_commands
from discord.ext import commands

class TicketControlView(discord.ui.View):
    """Näkymä, joka näkyy avatun tiketin sisällä."""
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti 🔒", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Tiketti suljetaan 5 sekunnin kuluttua...", ephemeral=False)
        # Odotetaan hetki ja poistetaan kanava
        await discord.utils.sleep_until(discord.utils.utcnow() + datetime.timedelta(seconds=5))
        await interaction.channel.delete()

class TicketView(discord.ui.View):
    """Pääpaneelin näkymä."""
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Avaa Tiketti 🎫", style=discord.ButtonStyle.primary, custom_id="open_ticket_btn")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        
        # Tarkistetaan onko tikettikategoria olemassa (vapaaehtoinen mutta suositeltu)
        # Voit asettaa tietyn kategorian ID:n tietokantaan, tässä luodaan se jos ei löydy
        category = discord.utils.get(guild.categories, name="TIKETIT")
        if not category:
            category = await guild.create_category("TIKETIT")

        # Määritetään oikeudet
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        # Luodaan kanava kategoriaan
        channel = await guild.create_text_channel(
            name=f"ticket-{user.name}", 
            overwrites=overwrites, 
            category=category,
            topic=f"Käyttäjän {user.name} avaama tuki-tiketti."
        )
        
        await interaction.response.send_message(f"✅ Tiketti avattu: {channel.mention}", ephemeral=True)
        
        # Lähetetään tervetuloviesti ja sulkemisnappi tikettiin
        embed = discord.Embed(
            title="Tiketti avattu!",
            description=f"Hei {user.mention}, ylläpito auttaa sinua pian.\n\nVoit sulkea tiketin alla olevasta napista, kun asia on hoidettu.",
            color=0x3498db
        )
        await channel.send(embed=embed, view=TicketControlView())

class Tiketit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tikettipaneeli", description="🎫 Luo tikettien avauspaneeli")
    @app_commands.checks.has_permissions(administrator=True)
    async def tikettipaneeli(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="Tarvitsetko apua?", 
            description="Paina nappia avataksesi uuden tiketin ylläpidolle.\n\n*Tiketti luo yksityisen kanavan sinun ja ylläpidon välille.*", 
            color=0x3498db
        )
        await interaction.response.send_message(embed=embed, view=TicketView())

async def setup(bot):
    await bot.add_cog(Tiketit(bot))
    # Rekisteröidään molemmat näkymät jotta ne toimivat bootin jälkeen
    bot.add_view(TicketView())
    bot.add_view(TicketControlView())
