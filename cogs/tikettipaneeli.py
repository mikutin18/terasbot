import discord
from discord import app_commands
from discord.ext import commands
import asyncio

class TicketControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti 🔒", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Estetään useat klikkaukset poistamalla nappi käytöstä
        button.disabled = True
        await interaction.response.edit_message(view=self)
        
        await interaction.followup.send("⚠️ Tiketti arkistoidaan ja suljetaan 5 sekunnin kuluttua...")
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
        
        # Haetaan asetukset
        config = await self.bot.config_col.find_one({"guild_id": guild.id}) if hasattr(self.bot, 'config_col') else {}
        staff_role_id = config.get("staff_role_id")
        category_id = config.get("ticket_category_id") # Lisää tämä kantaan!

        # Määritetään oikeudet
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True, embed_links=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, manage_channels=True, send_messages=True)
        }
        
        if staff_role_id:
            staff_role = guild.get_role(int(staff_role_id))
            if staff_role:
                overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        # Haetaan kategoria
        category = guild.get_channel(int(category_id)) if category_id else None

        # Luodaan kanava
        channel = await guild.create_text_channel(
            name=f"🎫-{user.name}",
            overwrites=overwrites,
            category=category,
            topic=f"Käyttäjän {user.name} tukitiketti. ID: {user.id}"
        )
        
        await interaction.response.send_message(f"✅ Tiketti avattu: {channel.mention}", ephemeral=True)
        
        # --- ÄLYKÄS AI-TERVEHDYS (Asynkroninen) ---
        ai_viesti = "Hei! Olen tuki-apulainen. Kerro asiasi, niin ylläpito auttaa sinua pian."
        
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = (f"Toimi TeräsBotin tuki-vastaanottajana. Käyttäjä {user.name} avasi juuri tiketin. "
                          f"Tervehdi häntä ja pyydä kuvailemaan ongelma. Max 2 lausetta.")
                
                # Suoritetaan AI-kutsu taustalla, jotta botti ei jäädy
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None, 
                    lambda: self.bot.ai.models.generate_content(model=self.bot.ai_malli, contents=prompt)
                )
                if response.text:
                    ai_viesti = response.text
            except Exception as e:
                print(f"AI-virhe tiketissä: {e}")

        embed = discord.Embed(
            title="Uusi tukipyyntö 🎫",
            description=f"Hei {user.mention}!\n\n{ai_viesti}",
            color=discord.Color.blue()
        )
        embed.set_footer(text="Voit sulkea tiketin alla olevasta napista.")
        
        await channel.send(content=f"{user.mention} | <@&{staff_role_id}>" if staff_role_id else user.mention, 
                           embed=embed, 
                           view=TicketControlView())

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
            color=discord.Color.dark_green()
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
