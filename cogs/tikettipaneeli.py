import discord
from discord import app_commands
from discord.ext import commands
import asyncio

class TicketControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti 🔒", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("⚠️ Tiketti suljetaan 5 sekunnin kuluttua...")
        await asyncio.sleep(5)
        await interaction.channel.delete() # type: ignore

class TicketView(discord.ui.View):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(timeout=None)

    @discord.ui.button(label="Avaa Tiketti 🎫", style=discord.ButtonStyle.primary, custom_id="open_ticket_btn")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        
        # Haetaan asetus DB:stä (esim. ylläpitorooli)
        config = await self.bot.config_col.find_one({"guild_id": guild.id}) # type: ignore
        staff_role_id = config.get("staff_role_id")
        
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False), # pyright: ignore[reportOptionalMemberAccess]
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, manage_channels=True) # type: ignore
        }
        
        if staff_role_id:
            staff_role = guild.get_role(int(staff_role_id)) # type: ignore
            if staff_role: overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True)

        channel = await guild.create_text_channel(name=f"ticket-{user.name}", overwrites=overwrites) # type: ignore
        await interaction.response.send_message(f"✅ Tiketti avattu: {channel.mention}", ephemeral=True)
        
        embed = discord.Embed(title="Tiketti avattu! 🎫", description=f"Hei {user.mention}, ylläpito auttaa sinua pian.")
        await channel.send(embed=embed, view=TicketControlView())

class Tiketit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tikettipaneeli", description="Luo paneeli tikettien avaamista varten")
    @app_commands.checks.has_permissions(administrator=True)
    async def paneeli(self, it: discord.Interaction):
        embed = discord.Embed(title="Tuki & Asiakaspalvelu", description="Paina nappia avataksesi uuden tiketin.")
        await it.channel.send(embed=embed, view=TicketView(self.bot)) # type: ignore
        await it.response.send_message("✅ Paneeli luotu.", ephemeral=True)

async def setup(bot):
    cog = Tiketit(bot)
    await bot.add_cog(cog)
    bot.add_view(TicketView(bot))
    bot.add_view(TicketControlView())
