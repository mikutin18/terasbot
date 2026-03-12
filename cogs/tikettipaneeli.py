import discord
from discord import app_commands
from discord.ext import commands
import datetime
import asyncio

class TicketControlView(discord.ui.View):
    """Näkymä, joka näkyy avatun tiketin sisällä."""
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti 🔒", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Estetään napin painaminen uudelleen
        button.disabled = True
        await interaction.response.edit_message(view=self)
        
        await interaction.followup.send("⚠️ **Tiketti suljetaan 5 sekunnin kuluttua...**")
        
        # Odotetaan 5 sekuntia ennen poistoa
        await asyncio.sleep(5)
        
        try:
            await interaction.channel.delete(reason=f"Tiketin sulki: {interaction.user}")
        except discord.NotFound:
            pass # Kanava poistettiin jo

class TicketView(discord.ui.View):
    """Pääpaneelin näkymä (Avaa Tiketti -nappi)."""
    def __init__(self, bot):
        self.bot = bot
        super().__init__(timeout=None)

    @discord.ui.button(label="Avaa Tiketti 🎫", style=discord.ButtonStyle.primary, custom_id="open_ticket_btn")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        
        # Tarkistetaan onko käyttäjällä jo avoin tiketti (vapaaehtoinen esto)
        existing_channel = discord.utils.get(guild.text_channels, name=f"ticket-{user.name.lower()}")
        if existing_channel:
            return await interaction.response.send_message(f"❌ Sinulla on jo avoin tiketti täällä: {existing_channel.mention}", ephemeral=True)

        # Haetaan kategoria tai luodaan se
        category = discord.utils.get(guild.categories, name="TIKETIT")
        if not category:
            category = await guild.create_category("TIKETIT")

        # Oikeudet: Vain käyttäjä, ylläpito ja botti näkevät kanavan
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True, embed_links=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
        }
        
        # Luodaan kanava
        channel = await guild.create_text_channel(
            name=f"ticket-{user.name}", 
            overwrites=overwrites, 
            category=category,
            topic=f"Käyttäjän {user.name} (ID: {user.id}) tuki-tiketti."
        )
        
        await interaction.response.send_message(f"✅ Tiketti luotu! Siirry tänne: {channel.mention}", ephemeral=True)
        
        # Tervetuloviesti tikettiin
        embed = discord.Embed(
            title="Tiketti avattu! 🎫",
            description=(
                f"Hei {user.mention}!\n\n"
                "Kerro asiasi mahdollisimman tarkasti, niin ylläpito auttaa sinua pian.\n"
                "Voit sulkea tämän kanavan alla olevasta napista, kun asia on selvä."
            ),
            color=0x3498db,
            timestamp=discord.utils.utcnow()
        )
        embed.set_footer(text="TeräsBot Tiketit")
        
        await channel.send(content=f"{user.mention} | <@&YLLÄPITO_ROOLI_ID_TÄHÄN>", embed=embed, view=TicketControlView())

class Tiketit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tikettipaneeli", description="🎫 Luo tikettien avauspaneeli")
    @app_commands.checks.has_permissions(administrator=True)
    async def tikettipaneeli(self, interaction: discord.Interaction):
        """Luo pysyvän viestin, jossa on nappi uuden tiketin avaamiseksi."""
        embed = discord.Embed(
            title="Asiakaspalvelu & Tuki", 
            description=(
                "Tarvitsetko apua tai haluatko ilmoittaa jotain ylläpidolle?\n\n"
                "**Paina nappia alta avataksesi uuden tiketin.**\n"
                "Tämä luo yksityisen kanavan, jossa voit keskustella tiimimme kanssa."
            ), 
            color=0x3498db
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        
        await interaction.response.send_message("✅ Tikettipaneeli luotu.", ephemeral=True)
        await interaction.channel.send(embed=embed, view=TicketView(self.bot))

async def setup(bot):
    await bot.add_cog(Tiketit(bot))
    # Rekisteröidään näkymät botin globaaliin tilaan, jotta napit toimivat restartin jälkeen
    bot.add_view(TicketView(bot))
    bot.add_view(TicketControlView())
