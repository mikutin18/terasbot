import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import io

# --- NÄKYMÄ: TIKETIN HALLINTA (Sulkeminen ja Loki) ---
class TicketControlView(discord.ui.View):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti 🔒", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        # Estetään tuplaklikkaus
        button.disabled = True
        await interaction.edit_original_response(view=self)
        
        channel = interaction.channel
        await interaction.followup.send("📑 Luodaan keskustelulokia ja suljetaan kanava...")

        # 1. Kerätään viestit lokia varten
        logi_teksti = f"TIKETTI-LOKI: {channel.name}\nAvattu: {channel.created_at.strftime('%d.%m.%Y %H:%M')}\n---\n\n"
        
        async for message in channel.history(limit=None, oldest_first=True):
            aika = message.created_at.strftime("%H:%M:%S")
            # Käytetään clean_contentia, jotta maininnat muuttuvat tekstiksi (@user -> nimi)
            sisalto = message.clean_content if message.content else "[Liitetiedosto tai Embed]"
            logi_teksti += f"[{aika}] {message.author.name}: {sisalto}\n"

        # 2. Luodaan tiedosto muistiin
        buffer = io.BytesIO(logi_teksti.encode('utf-8'))
        tiedosto = discord.File(fp=buffer, filename=f"loki-{channel.name}.txt")

        # 3. Lähetetään loki lokikanavalle
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        loki_kanava_id = config.get("ticket_log_channel_id") if config else None
        
        loki_kohde = interaction.guild.get_channel(loki_kanava_id) if loki_kanava_id else None
        ilmoitus = f"🔒 **Tiketti suljettu:** `{channel.name}`\nSulkija: {interaction.user.mention}"
        
        if loki_kohde:
            await loki_kohde.send(content=ilmoitus, file=tiedosto)
        else:
            # Varajärjestelmä: Lähetys sulkijalle jos lokikanavaa ei ole
            try:
                await interaction.user.send(content=f"Tässä suljetun tiketin `{channel.name}` loki:", file=tiedosto)
            except:
                pass

        await asyncio.sleep(3)
        try:
            await channel.delete()
        except Exception as e:
            print(f"Virhe kanavan poistossa: {e}")

# --- NÄKYMÄ: TIKETIN AVAAMINEN ---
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
        staff_role_id = config.get("staff_role_id")
        category_id = config.get("ticket_category_id")

        # Oikeuksien määritys
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True, embed_links=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, manage_channels=True, send_messages=True)
        }
        
        if staff_role_id:
            staff_role = guild.get_role(int(staff_role_id))
            if staff_role:
                overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        category = guild.get_channel(int(category_id)) if category_id else None

        # Luodaan kanava
        channel = await guild.create_text_channel(
            name=f"🎫-{user.name}",
            overwrites=overwrites,
            category=category,
            topic=f"Käyttäjän {user.name} tukitiketti."
        )
        
        await interaction.response.send_message(f"✅ Tiketti avattu kanavalle {channel.mention}", ephemeral=True)
        
        # AI-tervehdys
        ai_viesti = "Hei! Olen TeräsBotin tuki-apulainen. Kerro asiasi, niin ylläpito auttaa sinua pian."
        
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = (f"Toimi TeräsBotin tuki-vastaanottajana. Käyttäjä {user.name} avasi juuri tiketin. "
                          f"Tervehdi häntä ja pyydä häntä kuvailemaan ongelmansa. Max 2 lausetta.")
                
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
            description=f"Hei {user.mention}!\n\n**Viesti botilta:**\n{ai_viesti}",
            color=0x3498db
        )
        embed.set_footer(text="Ylläpito on ilmoitettu. Voit sulkea tiketin alta.")
        
        # Lähetetään viesti ja tägätään staff jos rooli löytyy
        staff_tag = f"<@&{staff_role_id}>" if staff_role_id else ""
        await channel.send(content=f"{user.mention} {staff_tag}", embed=embed, view=TicketControlView(self.bot))

# --- COG: PÄÄKOMENNOT ---
class Tiketit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="aseta_tiketit", description="⚙️ Määritä tikettien kategoria, rooli ja lokikanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tiketit(self, interaction: discord.Interaction, kategoria: discord.CategoryChannel, rooli: discord.Role, lokikanava: discord.TextChannel):
        await interaction.response.defer(ephemeral=True)
        
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {
                "ticket_category_id": kategoria.id,
                "staff_role_id": rooli.id,
                "ticket_log_channel_id": lokikanava.id
            }},
            upsert=True
        )
        
        await interaction.followup.send(f"✅ Asetukset tallennettu!\nKategoria: {kategoria.name}\nRooli: {rooli.name}\nLoki: {lokikanava.mention}")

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
        
        await interaction.channel.send(embed=embed, view=TicketView(self.bot))
        await interaction.response.send_message("✅ Tikettipaneeli luotu.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Tiketit(bot))
    # Rekisteröidään näkymät botin globaaliin tilaan, jotta ne toimivat ikuisesti
    bot.add_view(TicketView(bot))
    bot.add_view(TicketControlView(bot))
