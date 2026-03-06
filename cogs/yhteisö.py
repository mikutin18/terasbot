import discord
from discord import app_commands
from discord.ext import commands

# --- TIKETTIEN SULKEMISNAPPI ---
class TikettiSulje(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti", style=discord.ButtonStyle.danger, emoji="🔒", custom_id="sulje_tiketti")
    async def close_callback(self, interaction: discord.Interaction):
        await interaction.response.send_message("Tämä kanava poistetaan 5 sekunnin kuluttua...", ephemeral=False)
        # Odotetaan hetki ennen poistoa
        import asyncio
        await asyncio.sleep(5)
        await interaction.channel.delete()

# --- TIKETTIEN AVAUSNAPPI ---
class TikettiNappi(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Avaa Tiketti", style=discord.ButtonStyle.primary, emoji="🎫", custom_id="avaa_tiketti")
    async def button_callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        user = interaction.user
        
        # Tarkistetaan onko kanava jo olemassa (vapaaehtoinen lisäys)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        # Luodaan uusi tiketti-kanava
        kanava = await guild.create_text_channel(
            name=f"tiketti-{user.display_name.lower()}",
            overwrites=overwrites,
            topic=f"Käyttäjän {user.id} avunpyyntö"
        )
        
        await interaction.response.send_message(f"✅ Tiketti avattu kanavalla {kanava.mention}!", ephemeral=True)
        
        # Lähetetään tervetuloviesti JA sulkemisnappi uuteen kanavaan
        embed = discord.Embed(
            title="🎫 Uusi Tiketti",
            description=f"Hei {user.mention}! Kerro asiasi tässä viestissä.\n\nKun tiketti on valmis, voit sulkea sen alla olevalla painikkeella.",
            color=0x2d55ff
        )
        await kanava.send(embed=embed, view=TikettiSulje())

# --- YHTEISÖ MODUULI ---
class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tikettipaneeli", description="🎫 Luo interaktiivinen tikettipaneeli")
    @app_commands.checks.has_permissions(administrator=True)
    async def ticket_panel(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🎫 TeräsBot - Tukikeskus",
            description="Tarvitsetko apua ylläpidolta? Klikkaa painiketta avataksesi yksityisen tiketin.",
            color=0x2d55ff
        )
        await interaction.response.send_message("✅ Paneeli lähetetty!", ephemeral=True)
        await interaction.channel.send(embed=embed, view=TikettiNappi())

    @app_commands.command(name="tunnustus", description="🕵️ Lähetä anonyymi viesti")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        # Haetaan lokikanava tai lähetetään suoraan nykyiselle
        await interaction.response.send_message("✅ Tunnustuksesi on lähetetty!", ephemeral=True)
        await interaction.channel.send(f"🕵️ **Anonyymi tunnustus:** {viesti}")

    @app_commands.command(name="kysely", description="📊 Luo kysely reaktioilla")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="📊 Kysely", description=kysymys, color=0x2d55ff)
        await interaction.response.send_message("✅ Kysely luotu!", ephemeral=True)
        v = await interaction.channel.send(embed=embed)
        await v.add_reaction("✅")
        await v.add_reaction("❌")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
