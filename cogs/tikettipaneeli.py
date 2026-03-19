import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import io

# --- 1. TIKETIN HALLINTA (Sulkeminen ja Loki) ---
class TicketControlView(discord.ui.View):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti 🔒", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        # Estetään useat painallukset
        button.disabled = True
        await interaction.edit_original_response(view=self)
        
        channel = interaction.channel
        await interaction.followup.send("📑 Luodaan keskustelulokia ja suljetaan kanava...")

        # Kerätään viestit lokia varten
        logi_teksti = f"TIKETTI-LOKI: {channel.name}\n---\n\n"
        async for message in channel.history(limit=None, oldest_first=True):
            aika = message.created_at.strftime("%H:%M:%S")
            sisalto = message.clean_content if message.content else "[Liitetiedosto/Embed]"
            logi_teksti += f"[{aika}] {message.author.name}: {sisalto}\n"

        # Luodaan tiedosto muistiin
        buffer = io.BytesIO(logi_teksti.encode('utf-8'))
        tiedosto = discord.File(fp=buffer, filename=f"loki-{channel.name}.txt")

        # Haetaan lokikanava tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        loki_id = config.get("ticket_log_channel_id") if config else None
        loki_kanava = interaction.guild.get_channel(loki_id) if loki_id else None

        if loki_kanava:
            await loki_kanava.send(content=f"🔒 Tiketti `{channel.name}` suljettu.", file=tiedosto)
        else:
            # Jos lokikanavaa ei ole, lähetetään sulkijalle
            try:
                await interaction.user.send(content="Tässä suljetun tiketin loki:", file=tiedosto)
            except:
                pass

        await asyncio.sleep(3)
        await channel.delete()

# --- 2. TIKETIN AVAAMINEN ---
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
        staff_id = config.get("staff_role_id")
        cat_id = config.get("ticket_category_id")

        # Oikeudet
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, manage_channels=True)
        }
        
        staff_role = guild.get_role(staff_id) if staff_id else None
        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        # Luodaan kanava
        category = guild.get_channel(cat_id) if cat_id else None
        channel = await guild.create_text_channel(
            name=f"🎫-{user.name}",
            category=category,
            overwrites=overwrites
        )
        
        await interaction.response.send_message(f"✅ Tiketti avattu: {channel.mention}", ephemeral=True)

        # AI-tervehdys
        ai_viesti = "Hei! Kerro asiasi, niin ylläpito auttaa pian."
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = f"Tervehdi lyhyesti käyttäjää {user.name}, joka avasi tukitiketin TeräsTuvassa."
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(None, lambda: self.bot.ai.models.generate_content(model=self.bot.ai_malli, contents=prompt))
                ai_viesti = response.text if response.text else ai_viesti
            except:
                pass

        embed = discord.Embed(title="Tukipyyntö", description=ai_viesti, color=discord.Color.blue())
        await channel.send(content=f"{user.mention} {staff_role.mention if staff_role else ''}", embed=embed, view=TicketControlView(self.bot))

# --- 3. COG JA ASETUKSET ---
class Tiketit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="aseta_tiketit", description="⚙️ Määritä tikettien asetukset")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tiketit(self, interaction: discord.Interaction, kategoria: discord.CategoryChannel, rooli: discord.Role, lokikanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {
                "ticket_category_id": kategoria.id,
                "staff_role_id": rooli.id,
                "ticket_log_channel_id": lokikanava.id
            }},
            upsert=True
        )
        await interaction.response.send_message("✅ Asetukset päivitetty!", ephemeral=True)

    @app_commands.command(name="tikettipaneeli", description="Luo paneeli tikettien avaamista varten")
    @app_commands.checks.has_permissions(administrator=True)
    async def paneeli(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="Tuki & Asiakaspalvelu",
            description="Paina nappia avataksesi uuden tiketin.",
            color=discord.Color.green()
        )
        await interaction.channel.send(embed=embed, view=TicketView(self.bot))
        await interaction.response.send_message("Paneeli luotu.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Tiketit(bot))
    bot.add_view(TicketView(bot))
    bot.add_view(TicketControlView(bot))
