import discord
from discord import app_commands
from discord.ext import commands

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Avaa Tiketti", style=discord.ButtonStyle.primary, custom_id="open_ticket_btn")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        
        # Luodaan kanava
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        channel = await guild.create_text_channel(name=f"tiketti-{user.name}", overwrites=overwrites)
        await interaction.response.send_message(f"✅ Tiketti avattu: {channel.mention}", ephemeral=True)
        await channel.send(f"Tervetuloa {user.mention}! Ylläpito auttaa sinua pian.")

class Tiketit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tikettipaneeli", description="🎫 Luo tikettien avauspaneeli")
    async def tikettipaneeli(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Vain adminit!", ephemeral=True)
        
        embed = discord.Embed(title="Tarvitsetko apua?", description="Paina nappia avataksesi uuden tiketin ylläpidolle.", color=0x3498db)
        await interaction.response.send_message(embed=embed, view=TicketView())

async def setup(bot):
    await bot.add_cog(Tiketit(bot))
