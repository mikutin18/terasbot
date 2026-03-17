import discord
from discord import app_commands
from discord.ext import commands
import asyncio

class TicketControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti 🔒", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("⚠️ Tiketti arkistoidaan ja suljetaan 5 sekunnin kuluttua...")
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete()
        except Exception as e:
            print(f"Virhe kanavan poistossa: {e}")

class TicketView(discord.ui.View):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(timeout=None)

    @discord.ui.button(label="Avaa Tiketti 🎫", style=discord.ButtonStyle.primary, custom_id="open_ticket_btn")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        
        # Haetaan asetukset tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": guild.id}) if hasattr(self.bot, 'config_col') else {}
        staff_role_id = config.get("staff_role_id") if config else None
        
        # Määritetään oikeudet: Käyttäjä näkee, @everyone ei näe
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, manage_channels=True)
        }
        
        if staff_role_id:
            staff_role = guild.get_role(int(staff_role_id))
            if staff_role:
                overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        # Luodaan kanava
        channel = await guild.create_text_channel(
            name=f"🎫-{user.name}",
            overwrites=overwrites,
            topic=f"Käyttäjän {user.name} tukitiketti."
        )
        
        await interaction.response.send_message(f"✅ Tiketti avattu kanavalle {channel.mention}", ephemeral=True)
        
        # --- ÄLYKÄS AI-TERVEHDYS ---
        ai_viesti = "Hei! Olen TeräsBotin tuki-apulainen. Kerro asiasi, niin ylläpito auttaa sinua pian."
        
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                # Pyydetään Geminiltä uniikki ja palvelualtis tervehdys
                prompt = (f"Toimi TeräsBotin tuki-vastaanottajana. Käyttäjä {user.name} avasi juuri tiketin. "
                          f"Tervehdi häntä ja pyydä häntä kuvailemaan ongelmansa mahdollisimman tarkasti. "
                          f"Ole ystävällinen ja ammattimainen. Max 3 lausetta.")
                
                response = self.bot.ai.models.generate_content(model=self.bot.ai_malli, contents=prompt)
                ai_viesti = response.text
            except Exception as e:
                print(f"AI-virhe tiketissä: {e}")

        embed = discord.Embed(
            title="Uusi tukipyyntö 🎫",
            description=f"Hei {user.mention}!\n\n**Viesti botilta:**\n{ai_viesti}",
            color=0x3498db
        )
        embed.set_footer(text="Ylläpito on ilmoitettu. Voit sulkea tiketin alla olevasta napista.")
        
        await channel.send(embed=embed, view=TicketControlView())

class Tiketit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tikettipaneeli", description="Luo paneeli tikettien avaamista varten")
    @app_commands.checks.has_permissions(administrator=True)
    async def paneeli(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="Terästupa — Tuki & Asiakaspalvelu",
            description=(
                "Tarvitsetko apua tai haluatko ilmoittaa häiriöstä?\n\n"
                "Paina alla olevaa **Avaa Tiketti** -nappia luodaksesi yksityisen keskustelun ylläpidon kanssa."
            ),
            color=0x2ecc71
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        
        # Lähetetään paneeli kanavalle
        await interaction.channel.send(embed=embed, view=TicketView(self.bot))
        await interaction.response.send_message("✅ Tikettipaneeli luotu onnistuneesti.", ephemeral=True)

async def setup(bot):
    # Lisätään Cog
    await bot.add_cog(Tiketit(bot))
    # Rekisteröidään näkymät (tärkeää botin uudelleenkäynnistyksen kannalta)
    bot.add_view(TicketView(bot))
    bot.add_view(TicketControlView())
